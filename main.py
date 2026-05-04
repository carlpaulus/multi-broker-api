import uvicorn
from fastapi import FastAPI

from routers import data_router, positions_router, orders_router, options_router

app = FastAPI(title="Alpaca Trading API", version="1.0.0")

app.include_router(data_router.router)
app.include_router(positions_router.router)
app.include_router(orders_router.router)
app.include_router(options_router.router)


if __name__ == "__main__":
    uvicorn.run(app, port=9000)
