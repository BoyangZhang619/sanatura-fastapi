from fastapi import FastAPI
from pydantic import BaseModel

# 1. 初始化 FastAPI 实例
app = FastAPI()

# 2. 定义一个数据模型（用于接收 POST 请求的 JSON 数据）
class UserItem(BaseModel):
    name: str
    age: int
    tags: list[str] = []

# 3. 写一个简单的 GET 请求接口
@app.get("/")
async def read_root():
    return {"message": "欢迎来到 FastAPI 后端世界！"}

# 4. 写一个 POST 请求接口（接收刚才定义的 UserItem 数据）
@app.post("/users/")
async def create_user(user: UserItem):
    # 这里可以直接像操作 Python 对象一样操作 user
    greeting = f"你好，{user.name}！你今年 {user.age} 岁了。"
    return {
        "status": "success",
        "message": greeting,
        "received_tags": user.tags
    }