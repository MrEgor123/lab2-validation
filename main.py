from datetime import date, datetime
import re
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, field_validator, ValidationError
from starlette.templating import Jinja2Templates

app = FastAPI(title="LR2 Validation Demo")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Регулярные выражения для валидации
NAME_RE = re.compile(r"^[A-Za-z0-9 '\-]{3,60}$")
SKU_RE = re.compile(r"^[A-Z0-9\-]{4,12}$")

# Pydantic модель для входящих данных продукта
class ProductIn(BaseModel):
    name: str
    price: float
    category: str
    sku: str
    release_date: date
    rating: int | None = None

    # Валидаторы
    @field_validator("name")
    @classmethod
    # регулярное выражение для имени
    def name_ok(cls, v: str):
        if not NAME_RE.fullmatch(v.strip()):
            raise ValueError("name must be 3-60 chars; letters/digits/space/'/- only")
        return v.strip()

    @field_validator("price")
    @classmethod
    # роверка на количество десятичных знаков
    def price_ok(cls, v: float):
        if v < 1 or v > 100000:
            raise ValueError("price must be between 1 and 100000")
        if round(v, 2) != v:
            raise ValueError("price must have at most 2 decimals")
        return v

    @field_validator("category")
    @classmethod
    # проверка на допустимые категории
    def category_ok(cls, v: str):
        allowed = {"electronics", "books", "fashion", "home", "other"}
        if v not in allowed:
            raise ValueError(f"category must be one of: {', '.join(sorted(allowed))}")
        return v

    @field_validator("sku")
    @classmethod
    # регулярное выражение для SKU
    def sku_ok(cls, v: str):
        if not SKU_RE.fullmatch(v):
            raise ValueError("sku must match ^[A-Z0-9-]{4,12}$")
        return v

    @field_validator("release_date")
    @classmethod
    # проверка на дату не в будущем
    def date_ok(cls, v: date):
        if v > date.today():
            raise ValueError("release_date cannot be in the future")
        return v

    @field_validator("rating")
    @classmethod
    # проверка рейтинга от 1 до 5
    def rating_ok(cls, v: int | None):
        if v is None:
            return v
        if not (1 <= v <= 5):
            raise ValueError("rating must be an integer between 1 and 5")
        return v


@app.get("/", response_class=HTMLResponse)
# Главная страница с формой
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/submit")
# Обработка отправки формы
async def submit(
    name: str = Form(...),
    price: str = Form(...),
    category: str = Form(...),
    sku: str = Form(...),
    release_date: str = Form(...),
    rating: str | None = Form(None),
):
    # Предварительная обработка и валидация полей
    try:
        price_val = float(price)
    except ValueError:
        return JSONResponse(status_code=422, content={"ok": False, "errors": {"price": "price must be a number"}})

    # Валидация даты
    try:
        rd_val = datetime.strptime(release_date, "%Y-%m-%d").date()
    except ValueError:
        return JSONResponse(status_code=422, content={"ok": False, "errors": {"release_date": "invalid date format YYYY-MM-DD"}})

    rating_val = None
    if rating not in (None, "", "null"):
        # Валидация рейтинга
        try:
            rating_val = rating
        except ValueError:
            return JSONResponse(status_code=422, content={"ok": False, "errors": {"rating": "rating must be an integer"}})

    # Создание модели и валидация с помощью Pydantic
    try:
        product = ProductIn(
            name=name,
            price=price_val,
            category=category,
            sku=sku,
            release_date=rd_val,
            rating=rating_val,
        )
    except ValidationError as e:
        errors = {}
        for err in e.errors():
            loc = err.get("loc", ["?"])[0]
            msg = err.get("msg", "invalid value")
            errors[loc] = msg
        return JSONResponse(status_code=422, content={"ok": False, "errors": errors})

    # Добавление продукта в базу данных
    return JSONResponse(
        status_code=200,
        content=jsonable_encoder({
            "ok": True,
            "message": "product accepted",
            "data": product
        }),
    )