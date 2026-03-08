from fastapi import APIRouter
userRouter = APIRouter()

@userRouter.get('/login')
async def get_user():
    return {'hhh' : 222}