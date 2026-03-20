import requests
r = requests.post("http://localhost:8000/support/chat", json={"message": "test"})
print(r.status_code)
print(r.text)
