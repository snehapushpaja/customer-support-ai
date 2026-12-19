
import os
import asyncio

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

load_dotenv()

app = Flask(__name__)

# Groq AI connection
groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# Hindsight memory bank
BANK_ID = "customer-support-demo"


@app.route("/")
def home():
    return render_template("index.html")


async def process_message(message):

    memory_client = Hindsight(
        base_url="http://localhost:8888"
    )

    try:
        # STEP 1: Retrieve previous customer memories
        memory_result = await memory_client.arecall(
            bank_id=BANK_ID,
            query=message
        )

        memory_text = "\n".join(
            item.text for item in memory_result.results
        )

        # Limit memory context to reduce token usage
        memory_text = memory_text[:1500]

        # STEP 2: Generate AI response using Groq
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional and friendly customer "
                        "support agent. Answer clearly and politely. "
                        "Use relevant information from previous "
                        "customer memories and the current message. "
                        "Never invent order IDs, phone numbers, email "
                        "addresses, delivery dates, tracking details, "
                        "or support actions. Never claim that an email "
                        "or notification has been sent unless confirmed. "
                        "If you do not know something, honestly say so. "
                        "Do not suggest fake contact details.\n\n"
                        "Previous customer memories:\n"
                        + (
                            memory_text
                            if memory_text
                            else "No previous memories found."
                        )
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ]
        )

        reply = response.choices[0].message.content

        # STEP 3: Save customer message in Hindsight
        await memory_client.aretain(
            bank_id=BANK_ID,
            content=f"Customer message: {message}"
        )

        # STEP 4: Save AI response in Hindsight
        await memory_client.aretain(
            bank_id=BANK_ID,
            content=f"Assistant response: {reply}"
        )

        print("Customer message and AI response saved!")

        # STEP 5: Return response and retrieved memories
        return {
            "reply": reply,
            "memories": (
                memory_text.split("\n")
                if memory_text
                else []
            )
        }

    finally:
        await memory_client.aclose()


@app.route("/chat", methods=["POST"])
def chat():

    try:
        data = request.get_json()

        message = data.get("message", "").strip()

        if not message:
            return jsonify({
                "reply": "Please enter a message.",
                "memories": []
            }), 400

        result = asyncio.run(
            process_message(message)
        )

        return jsonify(result)

    except Exception as error:

        print("Chat error:", error)

        return jsonify({
            "reply": "Sorry, something went wrong. Please try again.",
            "memories": []
        }), 500


if __name__ == "__main__":
    app.run(debug=True)
