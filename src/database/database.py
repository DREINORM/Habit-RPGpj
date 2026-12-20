from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship
from sqlalchemy import create_engine, ForeignKey, DateTime, JSON, select, event
from sqlalchemy.engine import Engine
from datetime import datetime, timezone

@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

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
    telegram_id: Mapped[int] = mapped_column(unique=True, nullable=False, index=True)

    habits: Mapped[list["HabitModel"]] = relationship(
    back_populates="user",
    cascade="all, delete-orphan",
    passive_deletes=True
    )
    quests: Mapped[list["QuestModel"]] = relationship(
    back_populates="user",
    cascade="all, delete-orphan",
    passive_deletes=True
    )

class HabitModel(Base):
    __tablename__ = "habits"

    id: Mapped[int] = mapped_column(primary_key= True)
    user_id: Mapped[int] = mapped_column(
    ForeignKey("users.id", ondelete="CASCADE"),
    nullable=False
)
    name: Mapped[str]
    difficulty: Mapped[str]
    category: Mapped[str]
    frequency: Mapped[str]
    habit_type: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_completed: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_missed_check: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    days: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)

    user: Mapped["UserModel"] = relationship(
        back_populates="habits"
    )
    habit_history: Mapped[list["HabitHistoryModel"]] = relationship(
    back_populates="habit",
    cascade="all, delete-orphan",
    passive_deletes=True
    )
class HabitHistoryModel(Base):
    __tablename__ = "habit_history"

    id: Mapped[int] = mapped_column(primary_key= True)
    habit_id: Mapped[int] = mapped_column(
    ForeignKey("habits.id", ondelete="CASCADE"),
    nullable=False
    )
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str]
    xp_earned: Mapped[int] = mapped_column(default=0)
    penalty: Mapped[int] = mapped_column(default=0)
    habit: Mapped["HabitModel"] = relationship(
        back_populates="habit_history"
    )

class QuestModel(Base):
    __tablename__ = "quests"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
    ForeignKey("users.id", ondelete="CASCADE"),
    nullable=False
    )
    name: Mapped[str]
    category: Mapped[str]
    duration: Mapped[str]
    target: Mapped[int] = mapped_column(default=0, nullable=False)
    progress: Mapped[int] = mapped_column(default=0, nullable=False)
    xp_accumulated: Mapped[int] = mapped_column(default=0)
    is_completed: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    user: Mapped["UserModel"] = relationship(
        back_populates="quests"
    )

Base.metadata.create_all(engine)

def create_user(name, telegram_id):
    with SessionLocal.begin() as session:
        user = UserModel(
            name=name,
            telegram_id=telegram_id
        )
        session.add(user)
        session.flush()

        return user.id

def get_user_by_telegram_id(telegram_id):
    with SessionLocal() as session:
        return session.scalar(
            select(UserModel).where(
                UserModel.telegram_id == telegram_id
            )
        )
    
def get_all_telegram_ids():
    with SessionLocal() as session:
        return session.scalars(
            select(UserModel.telegram_id)
        ).all()
    
def get_user(user_id):
    with SessionLocal() as session:
        return session.get(UserModel, user_id)


def update_user(user_id, **kwargs):
    allowed_fields = {"name", "level", "xp", "gold", "health"}

    if not kwargs or not set(kwargs).issubset(allowed_fields):
        return False

    # Проверяем имя
    if "name" in kwargs:
        if not isinstance(kwargs["name"], str) or not kwargs["name"].strip():
            return False
        kwargs["name"] = kwargs["name"].strip()

    # Проверяем 
    numeric_fields = {"level", "xp", "gold", "health"}

    for field in numeric_fields:
        if field in kwargs:
            value = kwargs[field]

            if not isinstance(value, int) or isinstance(value, bool):
                return False

            if field == "level" and value < 1:
                return False

            if field in {"xp", "gold"} and value < 0:
                return False

            if field == "health" and not 0 <= value <= 100:
                return False

    with SessionLocal.begin() as session:
        user = session.get(UserModel, user_id)

        if user is None:
            return False

        for key, value in kwargs.items():
            setattr(user, key, value)

        return True


def delete_user(user_id):
    with SessionLocal.begin() as session:
        delete = session.get(UserModel, user_id)
        if delete is not None:
            session.delete(delete)
            return True
        return False

def create_habit(user_id, habit):
    with SessionLocal.begin() as session:
        user = session.get(UserModel, user_id)

        if user is None:
            return None

        hab = HabitModel(
            user_id=user_id,
            name=habit.name,
            difficulty=habit.difficulty,
            category=habit.category,
            frequency=habit.frequency,
            habit_type=habit.habit_type,
            days=habit.days
        )

        session.add(hab)
        session.flush()

        return hab.id
    
def get_habit(habit_id):
    with SessionLocal() as session:
        return session.get(HabitModel, habit_id)
    
def get_user_habits(user_id):
    with SessionLocal() as session:
        return session.scalars(
            select(HabitModel).where(HabitModel.user_id == user_id)
        ).all()

def update_habit(habit_id, **kwargs):
    allowed_fields = {
        "name", "difficulty", "category",
        "frequency", "habit_type", "days",
        "last_completed", "last_missed_check"
    }

    if not kwargs or not set(kwargs).issubset(allowed_fields):
        return False

    with SessionLocal.begin() as session:
        habit = session.get(HabitModel, habit_id)

        if habit is None:
            return False

        for key, value in kwargs.items():
            setattr(habit, key, value)

        return True

def delete_habit(habit_id):
    with SessionLocal.begin() as session:
        habit = session.get(HabitModel, habit_id)

        if habit is None:
            return False

        session.delete(habit)
        return True

def create_quest(user_id, quest):
    with SessionLocal.begin() as session:
        user = session.get(UserModel, user_id)

        if user is None:
            return None

        new_quest = QuestModel(
            user_id=user_id,
            name=quest.name,
            category=quest.category,
            duration=quest.duration,
            target=quest.target,
            progress=quest.progress,
            xp_accumulated=quest.xp_accumulated,
            is_completed=quest.is_completed
        )

        session.add(new_quest)
        session.flush()

        return new_quest.id

def get_quest(quest_id):
    with SessionLocal() as session:
        return session.get(QuestModel, quest_id)

def update_quest(quest_id, **kwargs):
    allowed_fields = {
        "name", "category", "duration",
        "target", "progress", "xp_accumulated",
        "is_completed"
    }

    if not kwargs or not set(kwargs).issubset(allowed_fields):
        return False

    with SessionLocal.begin() as session:
        quest = session.get(QuestModel, quest_id)

        if quest is None:
            return False

        for key, value in kwargs.items():
            setattr(quest, key, value)

        return True


def get_user_quests(user_id):
    with SessionLocal() as session:
        return session.scalars(
            select(QuestModel).where(QuestModel.user_id == user_id)
        ).all()

def delete_quest(quest_id):
    with SessionLocal.begin() as session:
        quest = session.get(QuestModel, quest_id)

        if quest is None:
            return False

        session.delete(quest)
        return True

def create_habit_history(habit_id, date, status, xp_earned=0, penalty=0):
    with SessionLocal.begin() as session:
        habit = session.get(HabitModel, habit_id)

        if habit is None:
            return None

        history = HabitHistoryModel(
            habit_id=habit_id,
            date=date,
            status=status,
            xp_earned=xp_earned,
            penalty=penalty
        )

        session.add(history)
        session.flush()

        return history.id

def get_habit_history(history_id):
    with SessionLocal() as session:
        return session.get(HabitHistoryModel, history_id)

def get_habit_history_list(habit_id):
    with SessionLocal() as session:
        return session.scalars(
            select(HabitHistoryModel).where(
                HabitHistoryModel.habit_id == habit_id
            )
        ).all()

def delete_habit_history(history_id):
    with SessionLocal.begin() as session:
        history = session.get(HabitHistoryModel, history_id)

        if history is None:
            return False

        session.delete(history)
        return True