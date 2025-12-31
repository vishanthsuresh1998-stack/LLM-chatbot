import requests

response = requests.post(
    "http://localhost:8000/ask",
    json={"question": "What is the revenue of Crayon in 2023?"}
)

print(response.json())
