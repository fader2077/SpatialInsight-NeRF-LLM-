"""簡單測試應用"""
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"msg": "hello"}

if __name__ == "__main__":
    import uvicorn
    print("Starting...")
    uvicorn.run(app, host="127.0.0.1", port=8001)
