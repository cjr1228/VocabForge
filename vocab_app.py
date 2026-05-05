import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import random
import csv
from datetime import datetime, timedelta

class VocabApp:
    def __init__(self, root):
        self.root = root
        self.root.title("VocabForge - 智能背单词")
        self.root.geometry("600x400")
        
        self.db_path = "vocabulary.db"
        self.init_database()
        
        self.current_words = []
        self.current_index = 0
        self.current_word = None
        
        self.create_widgets()
        self.load_review_words()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT UNIQUE NOT NULL,
                translation TEXT NOT NULL,
                next_review TEXT NOT NULL,
                interval INTEGER NOT NULL DEFAULT 1,
                ease_factor REAL NOT NULL DEFAULT 2.5,
                status TEXT NOT NULL DEFAULT 'learning'
            )
        ''')
        conn.commit()
        conn.close()
    
    def create_widgets(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="导入词库", command=self.import_csv)
        file_menu.add_command(label="导出词库", command=self.export_csv)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        word_menu = tk.Menu(menubar, tearoff=0)
        word_menu.add_command(label="添加新单词", command=self.add_word_dialog)
        word_menu.add_command(label="查看/编辑所有单词", command=self.show_word_list)
        menubar.add_cascade(label="单词管理", menu=word_menu)
        
        stats_menu = tk.Menu(menubar, tearoff=0)
        stats_menu.add_command(label="统计信息", command=self.show_stats)
        menubar.add_cascade(label="统计", menu=stats_menu)
        
        self.main_frame = ttk.Frame(self.root, padding="20")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        self.word_label = ttk.Label(
            self.main_frame, 
            text="VocabForge", 
            font=("Arial", 36, "bold"),
            foreground="#2c3e50"
        )
        self.word_label.pack(pady=40)
        
        self.translation_label = ttk.Label(
            self.main_frame, 
            text="", 
            font=("Arial", 20),
            foreground="#3498db"
        )
        self.translation_label.pack(pady=20)
        
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(pady=30)
        
        self.rate_buttons = []
        labels = ["1 - 完全不记得", "2 - 有印象但忘了", "3 - 记得很清楚", "4 - 很熟练"]
        
        for i, label in enumerate(labels):
            btn = ttk.Button(
                self.button_frame, 
                text=label, 
                command=lambda idx=i+1: self.rate_word(idx),
                padding=10
            )
            btn.grid(row=0, column=i, padx=5)
            self.rate_buttons.append(btn)
        
        self.status_bar = ttk.Label(
            self.root, 
            text="准备就绪", 
            relief=tk.SUNKEN, 
            anchor=tk.W
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def load_review_words(self):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT * FROM words WHERE next_review <= ? ORDER BY RANDOM()', (today,))
        self.current_words = c.fetchall()
        conn.close()
        
        self.current_index = 0
        if self.current_words:
            self.show_word()
            self.update_status(f"今日待复习：{len(self.current_words)} 个单词")
        else:
            self.word_label.config(text="恭喜！")
            self.translation_label.config(text="今天没有新单词要复习啦！")
            for btn in self.rate_buttons:
                btn.config(state=tk.DISABLED)
            self.update_status("今日复习已完成")
    
    def show_word(self):
        if 0 <= self.current_index < len(self.current_words):
            self.current_word = self.current_words[self.current_index]
            word = self.current_word[1]
            self.word_label.config(text=word)
            self.translation_label.config(text="")
            for btn in self.rate_buttons:
                btn.config(state=tk.NORMAL)
            self.update_status(f"正在复习：{self.current_index + 1}/{len(self.current_words)}")
        else:
            self.word_label.config(text="恭喜！")
            self.translation_label.config(text="今天的复习任务已完成！")
            for btn in self.rate_buttons:
                btn.config(state=tk.DISABLED)
            self.update_status("今日复习已完成")
    
    def rate_word(self, rating):
        if not self.current_word:
            return
        
        word_id = self.current_word[0]
        word = self.current_word[1]
        translation = self.current_word[2]
        interval = self.current_word[4]
        ease_factor = self.current_word[5]
        status = self.current_word[6]
        
        self.translation_label.config(text=translation)
        
        if rating == 1:
            new_interval = 1
            ease_factor = max(1.3, ease_factor - 0.2)
            new_status = 'learning'
        elif rating == 2:
            new_interval = interval
            ease_factor = max(1.3, ease_factor - 0.15)
        elif rating == 3:
            new_interval = int(interval * ease_factor)
            new_status = 'learning'
        elif rating == 4:
            new_interval = int(interval * ease_factor * 1.3)
            new_status = 'review'
        
        new_next_review = (datetime.now() + timedelta(days=new_interval)).strftime("%Y-%m-%d")
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            UPDATE words 
            SET next_review=?, interval=?, ease_factor=?, status=? 
            WHERE id=?
        ''', (new_next_review, new_interval, ease_factor, new_status, word_id))
        conn.commit()
        conn.close()
        
        self.current_index += 1
        
        for btn in self.rate_buttons:
            btn.config(state=tk.DISABLED)
        
        self.root.after(1500, self.show_word)
    
    def update_status(self, message):
        self.status_bar.config(text=message)
    
    def add_word_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("添加新单词")
        dialog.geometry("300x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="英文单词：").grid(row=0, column=0, padx=10, pady=10)
        word_entry = ttk.Entry(dialog, width=30)
        word_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(dialog, text="中文释义：").grid(row=1, column=0, padx=10, pady=10)
        trans_entry = ttk.Entry(dialog, width=30)
        trans_entry.grid(row=1, column=1, padx=10, pady=10)
        
        def add_word():
            word = word_entry.get().strip()
            translation = trans_entry.get().strip()
            
            if not word or not translation:
                messagebox.showwarning("警告", "请填写完整信息")
                return
            
            next_review = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            
            try:
                conn = sqlite3.connect(self.db_path)
                c = conn.cursor()
                c.execute('''
                    INSERT INTO words (word, translation, next_review)
                    VALUES (?, ?, ?)
                ''', (word, translation, next_review))
                conn.commit()
                conn.close()
                messagebox.showinfo("成功", "单词添加成功！")
                dialog.destroy()
            except sqlite3.IntegrityError:
                messagebox.showwarning("警告", "该单词已存在")
        
        ttk.Button(dialog, text="添加", command=add_word).grid(row=2, column=0, padx=10, pady=10)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=2, column=1, padx=10, pady=10)
        
        word_entry.focus()
    
    def show_word_list(self):
        list_window = tk.Toplevel(self.root)
        list_window.title("所有单词")
        list_window.geometry("800x500")
        
        tree = ttk.Treeview(list_window, columns=("word", "translation", "next_review", "interval", "status"), show="headings")
        tree.heading("word", text="单词")
        tree.heading("translation", text="释义")
        tree.heading("next_review", text="下次复习")
        tree.heading("interval", text="间隔(天)")
        tree.heading("status", text="状态")
        
        tree.column("word", width=150)
        tree.column("translation", width=200)
        tree.column("next_review", width=120)
        tree.column("interval", width=100)
        tree.column("status", width=100)
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT * FROM words ORDER BY word')
        words = c.fetchall()
        conn.close()
        
        for word in words:
            status_text = "学习中" if word[6] == 'learning' else "复习中"
            tree.insert("", tk.END, values=(word[1], word[2], word[3], word[4], status_text), tags=(word[0],))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        def edit_word():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("警告", "请选择要编辑的单词")
                return
            
            item = tree.item(selected[0])
            word_id = int(tree.item(selected[0], 'tags')[0])
            word = item['values'][0]
            translation = item['values'][1]
            
            edit_dialog = tk.Toplevel(list_window)
            edit_dialog.title("编辑单词")
            edit_dialog.geometry("300x150")
            
            ttk.Label(edit_dialog, text="英文单词：").grid(row=0, column=0, padx=10, pady=10)
            word_entry = ttk.Entry(edit_dialog, width=30)
            word_entry.insert(0, word)
            word_entry.grid(row=0, column=1, padx=10, pady=10)
            
            ttk.Label(edit_dialog, text="中文释义：").grid(row=1, column=0, padx=10, pady=10)
            trans_entry = ttk.Entry(edit_dialog, width=30)
            trans_entry.insert(0, translation)
            trans_entry.grid(row=1, column=1, padx=10, pady=10)
            
            def save_edit():
                new_word = word_entry.get().strip()
                new_trans = trans_entry.get().strip()
                
                if not new_word or not new_trans:
                    messagebox.showwarning("警告", "请填写完整信息")
                    return
                
                try:
                    conn = sqlite3.connect(self.db_path)
                    c = conn.cursor()
                    c.execute('UPDATE words SET word=?, translation=? WHERE id=?', (new_word, new_trans, word_id))
                    conn.commit()
                    conn.close()
                    messagebox.showinfo("成功", "单词已更新")
                    edit_dialog.destroy()
                    list_window.destroy()
                    self.show_word_list()
                except sqlite3.IntegrityError:
                    messagebox.showwarning("警告", "该单词已存在")
            
            ttk.Button(edit_dialog, text="保存", command=save_edit).grid(row=2, column=0, padx=10, pady=10)
            ttk.Button(edit_dialog, text="取消", command=edit_dialog.destroy).grid(row=2, column=1, padx=10, pady=10)
        
        def delete_word():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("警告", "请选择要删除的单词")
                return
            
            item = tree.item(selected[0])
            word_id = int(tree.item(selected[0], 'tags')[0])
            word = item['values'][0]
            
            if messagebox.askyesno("确认删除", f"确定要删除单词 '{word}' 吗？"):
                conn = sqlite3.connect(self.db_path)
                c = conn.cursor()
                c.execute('DELETE FROM words WHERE id=?', (word_id,))
                conn.commit()
                conn.close()
                tree.delete(selected[0])
                messagebox.showinfo("成功", "单词已删除")
        
        button_frame = ttk.Frame(list_window)
        button_frame.pack(pady=10)
        ttk.Button(button_frame, text="编辑", command=edit_word).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="删除", command=delete_word).pack(side=tk.LEFT, padx=10)
    
    def import_csv(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV文件", "*.csv")])
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)
                count = 0
                conn = sqlite3.connect(self.db_path)
                c = conn.cursor()
                
                for row in reader:
                    if len(row) >= 2:
                        word = row[0].strip()
                        translation = row[1].strip()
                        if word and translation:
                            next_review = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
                            try:
                                c.execute('INSERT INTO words (word, translation, next_review) VALUES (?, ?, ?)',
                                        (word, translation, next_review))
                                count += 1
                            except sqlite3.IntegrityError:
                                pass
                
                conn.commit()
                conn.close()
                messagebox.showinfo("成功", f"成功导入 {count} 个单词")
        except Exception as e:
            messagebox.showerror("错误", f"导入失败：{str(e)}")
    
    def export_csv(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV文件", "*.csv")])
        if not file_path:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute('SELECT word, translation FROM words ORDER BY word')
            words = c.fetchall()
            conn.close()
            
            with open(file_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["word", "translation"])
                for word in words:
                    writer.writerow(word)
            
            messagebox.showinfo("成功", "词库导出成功")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败：{str(e)}")
    
    def show_stats(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('SELECT COUNT(*) FROM words')
        total = c.fetchone()[0]
        
        c.execute('SELECT COUNT(*) FROM words WHERE status = ?', ('review',))
        mastered = c.fetchone()[0]
        
        today = datetime.now().strftime("%Y-%m-%d")
        c.execute('SELECT COUNT(*) FROM words WHERE next_review <= ?', (today,))
        today_review = c.fetchone()[0]
        
        conn.close()
        
        stats_text = f"""统计信息
━━━━━━━━━━━━━━━━━
总单词数：{total}
已掌握：{mastered}
今日待复习：{today_review}"""
        
        messagebox.showinfo("统计信息", stats_text)

if __name__ == "__main__":
    root = tk.Tk()
    app = VocabApp(root)
    root.mainloop()