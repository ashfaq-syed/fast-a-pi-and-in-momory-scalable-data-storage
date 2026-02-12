from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Float, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = "sqlite:///./store.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()
app = FastAPI()

# ---------------- DATABASE MODELS ----------------
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True)
    password = Column(String)

class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    price = Column(Float)
    quantity = Column(Integer)
    category = Column(String)
    discount = Column(Float)
    gst = Column(Float)
    final_price = Column(Float)
    total_stock_value = Column(Float)

Base.metadata.create_all(bind=engine)

# ---------------- Pydantic MODELS ----------------
class UserCreate(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class ItemCreate(BaseModel):
    name: str
    price: float
    quantity: int
    category: str
    discount: float
    gst: float

# ---------------- Dependency ----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------- REGISTER ----------------
@app.post("/register/")
def register(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="User already exists")
    db.add(User(username=user.username, password=user.password))
    db.commit()
    return {"message": "User registered successfully"}

# ---------------- LOGIN ----------------
@app.post("/login/")
def login(user: UserLogin, db: Session = Depends(get_db)):
    existing = db.query(User).filter(
        User.username == user.username,
        User.password == user.password
    ).first()
    if not existing:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"message": "Login successful"}

# ---------------- CREATE ITEM ----------------
@app.post("/items/")
def create_item(item: ItemCreate, db: Session = Depends(get_db)):
    if db.query(Item).filter(Item.name == item.name).first():
        raise HTTPException(status_code=400, detail="Item already exists")
    discounted_price = item.price - (item.price * item.discount / 100)
    final_price = discounted_price + (discounted_price * item.gst / 100)
    total_stock_value = final_price * item.quantity
    db_item = Item(
        name=item.name,
        price=item.price,
        quantity=item.quantity,
        category=item.category,
        discount=item.discount,
        gst=item.gst,
        final_price=round(final_price,2),
        total_stock_value=round(total_stock_value,2)
    )
    db.add(db_item)
    db.commit()
    return {
        "message": "Item created successfully",
        "final_price_per_item": round(final_price,2),
        "total_stock_value": round(total_stock_value,2)
    }

# ---------------- GET ALL ITEMS ----------------
@app.get("/items/")
def get_items(db: Session = Depends(get_db)):
    return db.query(Item).all()

# ---------------- GET SINGLE ITEM ----------------
@app.get("/items/{name}")
def get_item(name: str, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.name == name).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

# ---------------- UPDATE ITEM ----------------
@app.put("/items/{name}")
def update_item(name: str, updated_item: ItemCreate, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.name == name).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    discounted_price = updated_item.price - (updated_item.price * updated_item.discount / 100)
    final_price = discounted_price + (discounted_price * updated_item.gst / 100)
    total_stock_value = final_price * updated_item.quantity

    item.price = updated_item.price
    item.quantity = updated_item.quantity
    item.category = updated_item.category
    item.discount = updated_item.discount
    item.gst = updated_item.gst
    item.final_price = round(final_price, 2)
    item.total_stock_value = round(total_stock_value, 2)

    db.commit()
    return {"message": "Item updated successfully"}

# ---------------- DELETE ITEM ----------------
@app.delete("/items/{name}")
def delete_item(name: str, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.name == name).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(item)
    db.commit()
    return {"message": "Item deleted successfully"}