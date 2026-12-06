import json
from urllib.request import urlopen

url = "https://jsonplaceholder.typicode.com/users"
text = urlopen(url).read().decode("utf-8")
users = json.loads(text)

for user in users[:3]:
    print(user["name"], user["email"], user["phone"])