
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

VECTOR_STORE_ID = os.getenv("OPENAI_VECTOR_STORE_ID")

if not VECTOR_STORE_ID:
    raise ValueError("OPENAI_VECTOR_STORE_ID chưa được cấu hình trong .env")

counts = {
    "completed": 0,
    "in_progress": 0,
    "failed": 0,
    "cancelled": 0
}

failed_files = []

# Phân trang thủ công
after = None

while True:
    params = {
        "vector_store_id": VECTOR_STORE_ID,
        "limit": 100
    }

    if after:
        params["after"] = after

    page = client.vector_stores.files.list(**params)

    for file in page.data:
        counts[file.status] = counts.get(file.status, 0) + 1

        if file.status in ("failed", "cancelled"):
            failed_files.append(file)

    if not page.has_more:
        break

    after = page.last_id

# Hiển thị lỗi nếu có
for file in failed_files:
    print(f"\n{file.status}: {file.id}")

    if file.last_error:
        print("Error:", file.last_error.message)

print("\n===== INDEXING SUMMARY =====")
print("Completed:", counts["completed"])
print("In progress:", counts["in_progress"])
print("Failed:", counts["failed"])
print("Cancelled:", counts["cancelled"])
print("Total:", sum(counts.values()))
