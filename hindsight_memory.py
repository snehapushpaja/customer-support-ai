
import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

# Connect to Hindsight Cloud
client = Hindsight(
    base_url="http://localhost:8888"
)
# One memory bank for our demo customer
BANK_ID = "customer-support-demo"


def setup_memory():
    """Create the customer support memory bank."""
    client.create_bank(
        bank_id=BANK_ID,
        name="Customer Support Agent"
    )
    print("Hindsight memory bank is ready!")


def save_memory(message):
    """Save a customer conversation."""
    client.retain(
        bank_id=BANK_ID,
        content=message
    )
    print("Customer memory saved!")


def get_memories(question):
    """Retrieve relevant customer memories."""
    result = client.recall(
        bank_id=BANK_ID,
        query=question
    )

    memories = [item.text for item in result.results]
    return "\n".join(memories)


if __name__ == "__main__":
    try:
        setup_memory()

        save_memory(
            "Customer Rahul has order #456 delayed. "
            "He prefers email updates."
        )

        print("\nSearching customer memory...")
        memories = get_memories(
            "What is Rahul's order issue and communication preference?"
        )

        print("\nRetrieved memories:")
        print(memories if memories else "No memories found.")

    except Exception as error:
        print("\nHindsight connection error:")
        print(error)

    finally:
    client.close()