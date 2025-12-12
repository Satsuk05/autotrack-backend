from fastapi import FastAPI

app = FastAPI()
class Sum(int a, int b):
    return a+b;

@app.get("/requests")
def get_requests():

    return "Hello Mazafaka"

