import customtkinter as ctk
import json
import time
import threading
from llama_cpp import Llama
from customtkinter import filedialog

# Configuration
MODEL_PATH = "./models/your-model-file.gguf" 

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ExSimCloneV2(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Boson ExSim Clone - CCNA v2.0")
        self.geometry("950x650")
        
        self.exam_data = None
        self.questions = []
        self.time_limit = 0
        self.current_q_index = 0
        self.score_log = {}
        self.user_answers = []
        self.llm = None 
        
        self.show_start_screen()

    def show_start_screen(self):
        for widget in self.winfo_children():
            widget.destroy()

        self.start_frame = ctk.CTkFrame(self)
        self.start_frame.pack(expand=True)

        ctk.CTkLabel(self.start_frame, text="Boson ExSim Clone v2.0", font=("Arial", 28, "bold")).pack(pady=20)
        
        self.file_label = ctk.CTkLabel(self.start_frame, text="No exam loaded.", font=("Arial", 14))
        self.file_label.pack(pady=10)

        load_btn = ctk.CTkButton(self.start_frame, text="Load v2.0 JSON Question Bank", command=self.load_file)
        load_btn.pack(pady=10)

        self.start_btn = ctk.CTkButton(self.start_frame, text="Start Exam", state="disabled", command=self.start_exam_ui)
        self.start_btn.pack(pady=10)

    def load_file(self):
        file_path = filedialog.askopenfilename(
            title="Select Exam JSON",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    self.exam_data = json.load(f)
                
                if "questions" in self.exam_data and "time_limit_minutes" in self.exam_data:
                    self.file_label.configure(text=f"Loaded: {self.exam_data.get('exam', 'Custom Exam')}")
                    self.start_btn.configure(state="normal")
                else:
                    self.file_label.configure(text="Invalid JSON structure.", text_color="#ff5555")
                    self.start_btn.configure(state="disabled")
            except Exception as e:
                self.file_label.configure(text=f"Error: {e}", text_color="#ff5555")

    def start_exam_ui(self):
        self.questions = self.exam_data["questions"]
        self.time_limit = self.exam_data["time_limit_minutes"] * 60
        self.current_q_index = 0
        self.score_log = {q["domain"]: {"correct": 0, "total": 0} for q in self.questions}
        self.user_answers = []

        self.start_frame.destroy()
        self.setup_ui()
        self.start_timer()

    def setup_ui(self):
        self.header_frame = ctk.CTkFrame(self)
        self.header_frame.pack(fill="x", padx=20, pady=10)
        
        self.progress_label = ctk.CTkLabel(self.header_frame, text="Question 1 of N", font=("Arial", 14, "bold"))
        self.progress_label.pack(side="left", padx=10)
        
        self.timer_label = ctk.CTkLabel(self.header_frame, text="Time Remaining: 00:00", text_color="#ff5555", font=("Arial", 14, "bold"))
        self.timer_label.pack(side="right", padx=10)

        self.q_frame = ctk.CTkFrame(self)
        self.q_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.q_text = ctk.CTkTextbox(self.q_frame, font=("Arial", 16), wrap="word", height=120)
        self.q_text.pack(fill="x", padx=20, pady=20)
        self.q_text.configure(state="disabled")

        self.options_frame = ctk.CTkFrame(self.q_frame, fg_color="transparent")
        self.options_frame.pack(fill="x", padx=40, pady=10)
        
        self.footer_frame = ctk.CTkFrame(self)
        self.footer_frame.pack(fill="x", padx=20, pady=20)
        
        self.next_btn = ctk.CTkButton(self.footer_frame, text="Submit & Next", command=self.next_question)
        self.next_btn.pack(side="right", padx=10)

        self.input_widgets = []
        self.q_type = "single"
        
        self.load_question()

    def start_timer(self):
        self.start_time = time.time()
        self.update_timer()

    def update_timer(self):
        elapsed = time.time() - self.start_time
        remaining = max(0, self.time_limit - int(elapsed))
        
        mins, secs = divmod(remaining, 60)
        self.timer_label.configure(text=f"Time Remaining: {mins:02d}:{secs:02d}")
        
        if remaining > 0 and self.current_q_index < len(self.questions):
            self.after(1000, self.update_timer)
        elif remaining == 0:
            self.finish_exam()

    def load_question(self):
        if self.current_q_index >= len(self.questions):
            self.finish_exam()
            return
            
        q = self.questions[self.current_q_index]
        self.q_type = q.get("type", "single")
        self.progress_label.configure(text=f"Question {self.current_q_index + 1} of {len(self.questions)} | Domain: {q['domain']}")
        
        self.q_text.configure(state="normal")
        self.q_text.delete("1.0", "end")
        self.q_text.insert("1.0", q["text"])
        self.q_text.configure(state="disabled")
        
        for w in self.input_widgets:
            w.destroy()
        self.input_widgets.clear()
        
        if self.q_type == "single":
            self.selected_var = ctk.StringVar(value="")
            for option in q["options"]:
                rb = ctk.CTkRadioButton(self.options_frame, text=option, variable=self.selected_var, value=option, font=("Arial", 14))
                rb.pack(anchor="w", pady=10)
                self.input_widgets.append(rb)
        
        elif self.q_type == "multiple":
            self.checkbox_vars = {}
            for option in q["options"]:
                var = ctk.StringVar(value="")
                cb = ctk.CTkCheckBox(self.options_frame, text=option, variable=var, onvalue=option, offvalue="", font=("Arial", 14))
                cb.pack(anchor="w", pady=10)
                self.checkbox_vars[option] = var
                self.input_widgets.append(cb)

    def next_question(self):
        q = self.questions[self.current_q_index]
        
        if self.q_type == "single":
            user_ans = [self.selected_var.get()]
            if not user_ans[0]:
                return 
            is_correct = (user_ans == q["correct_answer"])
            
        elif self.q_type == "multiple":
            user_ans = [var.get() for var in self.checkbox_vars.values() if var.get()]
            if not user_ans:
                return 
            is_correct = sorted(user_ans) == sorted(q["correct_answer"])
        
        self.score_log[q["domain"]]["total"] += 1
        if is_correct:
            self.score_log[q["domain"]]["correct"] += 1
            
        self.user_answers.append({
            "question": q["text"],
            "user_ans": user_ans,
            "correct_ans": q["correct_answer"],
            "is_correct": is_correct
        })
        
        self.current_q_index += 1
        self.load_question()

    def finish_exam(self):
        self.header_frame.destroy()
        self.q_frame.destroy()
        self.footer_frame.destroy()
        
        res_frame = ctk.CTkScrollableFrame(self)
        res_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(res_frame, text="Exam Complete", font=("Arial", 24, "bold")).pack(pady=10)
        
        for domain, stats in self.score_log.items():
            if stats["total"] > 0:
                pct = (stats["correct"] / stats["total"]) * 100
                color = "#55ff55" if pct >= 80 else "#ff5555"
                ctk.CTkLabel(res_frame, text=f"{domain}: {pct:.1f}% ({stats['correct']}/{stats['total']})", text_color=color).pack(pady=2)

        ctk.CTkLabel(res_frame, text="\nAI Explanations for Incorrect Answers:", font=("Arial", 18, "bold")).pack(pady=10)
        
        for ans in self.user_answers:
            if not ans["is_correct"]:
                q_lbl = ctk.CTkLabel(res_frame, text=f"Q: {ans['question']}\nYou answered: {ans['user_ans']} \n(Correct: {ans['correct_ans']})", justify="left")
                q_lbl.pack(anchor="w", pady=5)
                
                exp_text = ctk.CTkTextbox(res_frame, height=90, wrap="word")
                exp_text.pack(fill="x", pady=5)
                
                threading.Thread(target=self.generate_explanation, args=(ans, exp_text), daemon=True).start()
                
        ctk.CTkButton(res_frame, text="Load Another Exam", command=self.show_start_screen).pack(pady=20)

    def generate_explanation(self, ans, text_widget):
        if not self.llm:
            text_widget.insert("1.0", "Loading local AI model...")
            try:
                self.llm = Llama(model_path=MODEL_PATH, n_ctx=2048, verbose=False)
            except Exception as e:
                text_widget.delete("1.0", "end")
                text_widget.insert("1.0", f"Error loading model: {e}")
                return

        prompt = f"Explain why {ans['correct_ans']} is the correct answer to the networking question: '{ans['question']}', and why {ans['user_ans']} is incorrect. Keep it educational and concise."
        
        text_widget.delete("1.0", "end")
        text_widget.insert("1.0", "Thinking...")
        
        try:
            response = self.llm(prompt, max_tokens=150, stop=["Q:", "\n\n"])
            explanation = response['choices'][0]['text'].strip()
            
            text_widget.delete("1.0", "end")
            text_widget.insert("1.0", explanation)
        except Exception as e:
            text_widget.delete("1.0", "end")
            text_widget.insert("1.0", "Failed to generate explanation.")

if __name__ == "__main__":
    app = ExSimCloneV2()
    app.mainloop()
