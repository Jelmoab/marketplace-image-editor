from fastapi import FastAPI, Body
from pydantic import BaseModel

app = FastAPI()

class TestRequest(BaseModel):
    example_paths: list[str]
    marketplace_id: str

@app.post("/test")
async def test_endpoint(request: TestRequest = Body(...)):
    return {"received": request.model_dump()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
