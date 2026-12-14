from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy import create_engine, select

engine = create_engine("sqlite:///habit_rpg.db")
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass

class UserModel(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str]
    level: Mapped[int] = mapped_column(default = 1)
    xp: Mapped[int] = mapped_column(default = 0)
    gold: Mapped[int] = mapped_column(default = 0)
    health: Mapped[int] = mapped_column(default = 100)

Base.metadata.create_all(engine)

session = SessionLocal()

user = UserModel(name="Айбулат")
session.add(user)
session.commit()

result = session.scalars(
    select(UserModel)
).all()

print(result)
for user in result:
    print(user.name)