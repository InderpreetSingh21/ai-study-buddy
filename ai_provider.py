import os, json, re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

print("DEBUG: API KEY loaded?", bool(os.getenv("OPENAI_API_KEY")))

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---------------- CHAT ----------------
def chat_with_ai(message: str) -> str:
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful AI study assistant."},
            {"role": "user", "content": message}
        ]
    )
    return completion.choices[0].message.content.strip()

# ---------------- HELPER: Safe JSON parse ----------------
def safe_json_parse(text: str):
    try:
        return json.loads(text)
    except:
        match = re.search(r"\[.*\]", text, re.S)  # extract JSON array
        if match:
            return json.loads(match.group(0))
        raise

# ---------------- FLASHCARDS ----------------
def generate_flashcards(notes: str):
    try:
        prompt = f"""
        Turn the following study notes into JSON flashcards.
        Each flashcard must have 'question' and 'answer'.

        Notes:
        {notes}

        Return JSON ONLY, in this format:
        [
            {{"question": "Question text", "answer": "Answer text"}},
            ...
        ]
        """
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
        )
        data = completion.choices[0].message.content.strip()
        return safe_json_parse(data)   # ✅ ensure clean JSON
    except Exception as e:
        return [{"question": "Error generating flashcards", "answer": str(e)}]

# ---------------- QUIZ ----------------
def generate_quiz(notes: str):
    try:
        prompt = f"""
        Create 3 multiple-choice quiz questions from these notes:
        {notes}

        Each quiz item must have:
        - "question": the question text
        - "options": an array of 4 choices
        - "answer": the correct choice text (must match one option)

        Return JSON ONLY in this format:
        [
            {{
                "question": "What is ...?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "Option B"
            }},
            ...
        ]
        """

        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )

        data = completion.choices[0].message.content.strip()
        return safe_json_parse(data)   # ✅ clean parse
    except Exception as e:
        return [{
            "question": "Error generating quiz",
            "options": [],
            "answer": str(e)
        }]

