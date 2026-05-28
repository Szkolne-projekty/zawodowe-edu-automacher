import os
import json
import re
import logging
from typing import Dict, Any, List, Optional
from playwright.sync_api import sync_playwright, Page, BrowserContext
import google.generativeai as genai

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)

class ExamSolver:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self._init_ai_model()

    def _load_config(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Configuration file not found: {path}")
        with open(path, 'r', encoding='utf-8') as file:
            return json.load(file)

    def _init_ai_model(self) -> None:
        genai.configure(api_key=self.config["gemini_api_key"])
        self.model = genai.GenerativeModel('gemini-3.1-flash-lite')

    def _build_prompt(self, questions_data: Dict[str, Any]) -> List[Any]:
        profession = self.config["exam"]["profession"]
        qualification = self.config["exam"]["qualification"]

        instructions = (
            f"Solve the vocational exam ({qualification} - {profession}). "
            "Return the output STRICTLY as a valid JSON object where keys are question numbers (strings) "
            "and values are correct answer identifiers (1, 2, 3, or 4). "
            "Do not include markdown tags, explanations, or any other text. "
            "Expected format: {\"1\": 2, \"2\": 4}\n\n"
        )
        
        contents = [instructions]

        for q_num, data in questions_data.items():
            q_text = f"\n[Q{q_num}]\n{data['text']}\nAnswers:\n{data['answers']}\n"
            if data['videos']:
                q_text += f"Related videos: {', '.join(data['videos'])}\n"
            
            contents.append(q_text)
            
            for img_bytes in data['images']:
                contents.append({
                    "mime_type": "image/png",
                    "data": img_bytes
                })

        return contents

    def _get_ai_answers(self, questions_data: Dict[str, Any]) -> Dict[str, int]:
        logging.info("Requesting answers from AI model...")
        contents = self._build_prompt(questions_data)
        
        try:
            response = self.model.generate_content(contents)
            match = re.search(r'\{.*\}', response.text, re.DOTALL)
            
            if not match:
                raise ValueError("Valid JSON structure not found in AI response.")
                
            return json.loads(match.group(0))
            
        except Exception as e:
            logging.error(f"AI processing failed: {e}")
            return {}

    def _handle_consent(self, page: Page) -> None:
        try:
            consent_btn = page.wait_for_selector('.fc-cta-consent', timeout=2000)
            if consent_btn:
                consent_btn.click()
        except Exception:
            pass

    def _setup_exam(self, page: Page) -> None:
        logging.info("Configuring new exam instance...")
        page.goto(self.config["urls"]["exam_generator"])
        self._handle_consent(page)

        profession = self.config["exam"]["profession"]
        qualification = self.config["exam"]["qualification"]

        page.select_option('#profession', value=profession)
        page.wait_for_timeout(500)
        page.select_option('#qualification', value=qualification)
        
        page.click('#startExam')
        page.wait_for_url('**/egzamin/*/', timeout=15000)
        page.wait_for_selector("#examContainer")
        logging.info(f"Exam generated successfully: {page.url}")

    def _scrape_questions(self, page: Page) -> Dict[str, Any]:
        logging.info("Scraping exam data...")
        questions_data = {}

        for q_num in range(1, 41):
            page.locator(f'button[data-question="{q_num}"]').click()
            page.wait_for_timeout(600)
            
            images_bytes = []
            img_elements = page.locator(".question-content img").all()
            for img in img_elements:
                try:
                    images_bytes.append(img.screenshot())
                except Exception:
                    pass

            videos = []
            iframe_elements = page.locator(".question-content iframe").all()
            for iframe in iframe_elements:
                src = iframe.get_attribute("src")
                if src and "youtube.com/embed/" in src:
                    video_id = src.split("embed/")[1].split("?")[0]
                    videos.append(f"https://www.youtube.com/watch?v={video_id}")

            answers_text = "".join(
                f"{btn.get_attribute('data-answer')}. {btn.locator('span[itemprop=\"text\"]').inner_text()}\n"
                for btn in page.locator("button.answer-btn").all()
            )

            questions_data[str(q_num)] = {
                "text": page.locator(".question-content").inner_text(),
                "answers": answers_text,
                "images": images_bytes,
                "videos": videos
            }
            
        logging.info("Successfully extracted 40 questions.")
        return questions_data

    def _submit_answers(self, page: Page, answers: Dict[str, Any]) -> None:
        logging.info("Submitting answers...")
        for q_num in range(1, 41):
            q_num_str = str(q_num)
            chosen_id = str(answers.get(q_num_str, "1"))
            
            page.locator(f'button[data-question="{q_num_str}"]').click()
            page.wait_for_timeout(200)
            
            try:
                page.locator(f'button.answer-btn[data-answer="{chosen_id}"]').click()
            except Exception:
                page.locator('button.answer-btn[data-answer="1"]').click()
                
            page.wait_for_timeout(150)

    def _finish_exam(self, page: Page) -> None:
        logging.info("Finalizing exam...")
        page.locator("#finishExam").click()
        page.wait_for_selector("#confirmModalAction")
        page.locator("#confirmModalAction").click()
        logging.info("Exam completed and submitted.")

    def run(self) -> None:
        session_id = self.config.get("session_id")
        if not session_id:
            logging.error("session_id is missing in config.json")
            return

        exam_count = self.config.get("exam_count", 1)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context(viewport={"width": 1920, "height": 1080})
            
            context.add_cookies([{
                "name": "sessionid",
                "value": session_id,
                "domain": "zawodowe.edu.pl",
                "path": "/"
            }])

            page = context.new_page()
            
            page.goto(self.config["urls"]["base"])
            if page.locator('a[data-login-modal]').is_visible():
                logging.error("Authentication failed. Invalid or expired session_id.")
                browser.close()
                return

            logging.info(f"Authentication verified. Starting process for {exam_count} exams.")

            for current_exam in range(1, exam_count + 1):
                logging.info(f"--- Execution started: Exam {current_exam} of {exam_count} ---")
                
                try:
                    self._setup_exam(page)
                    questions_data = self._scrape_questions(page)
                    
                    answers_json = self._get_ai_answers(questions_data)
                    if not answers_json:
                        logging.error("Processing halted due to missing AI response.")
                        break

                    self._submit_answers(page, answers_json)
                    self._finish_exam(page)
                    
                    logging.info(f"--- Execution completed: Exam {current_exam} of {exam_count} ---")
                    
                    if current_exam < exam_count:
                        logging.info("Waiting 3 seconds before initiating next cycle...")
                        page.wait_for_timeout(3000)
                        
                except Exception as cycle_error:
                    logging.error(f"Error during exam cycle {current_exam}: {cycle_error}")
                    break

            browser.close()

if __name__ == "__main__":
    solver = ExamSolver()
    solver.run()