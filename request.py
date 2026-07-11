import requests

# 1. 向 GET 接口发请求
response_get = requests.get("http://127.0.0.1:8000/")
print("GET 接口返回：", response_get.json())


# 2. 向 POST 接口发请求（带上 JSON 数据）
payload = {
    "name": "张三",
    "age": 25,
    "tags": ["Python", "Backend", "FastAPI"]
}

response_post = requests.post("http://127.0.0.1:8000/users/", json=payload)
print("POST 接口返回：", response_post.json())