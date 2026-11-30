from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from database import get_db
import models
import schemas
from security import hash_password, verify_password, create_access_token, get_current_user

app = FastAPI(title="מערכת ניהול משימות")


# ---------- Authentication (פתוחים ללא טוקן) ----------
@app.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.name == user.name).first():
        raise HTTPException(status_code=400, detail="שם המשתמש כבר תפוס")
    if db.query(models.User).filter(models.User.email == user.email).first():
        raise HTTPException(status_code=400, detail="כתובת האימייל כבר קיימת במערכת")

    new_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hash_password(user.password),
        role="user"  # הרשמה תמיד מעניקה הרשאת משתמש רגיל
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.name == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="שם משתמש או סיסמה שגויים",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}


# ---------- Users (דורש JWT) ----------
@app.get("/users", response_model=list[schemas.UserOut])
def get_users(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # מנהל ומזכיר רואים את כולם; משתמש רגיל רואה רק את עצמו
    if current_user.role in ["admin", "secretary"]:
        return db.query(models.User).all()
    return [current_user]


@app.get("/users/{user_id}", response_model=schemas.UserOut)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="המשתמש לא נמצא")
    if current_user.role == "user" and user.id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לצפות בפרטי משתמש אחר")
    return user


@app.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="רק מנהל רשאי למחוק משתמשים")
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="המשתמש לא נמצא")
    db.delete(user)
    db.commit()
    return {"message": "המשתמש נמחק"}


# ---------- Projects (דורש JWT) ----------
@app.post("/projects", response_model=schemas.ProjectOut, status_code=201)
def create_project(
    project: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # מזכיר מוגבל לקריאה בלבד; יצירת פרויקט מערכתית מותרת למנהל בלבד
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="אין הרשאה ליצור פרויקטים")
    new_project = models.Project(**project.model_dump())
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return new_project


@app.get("/projects", response_model=list[schemas.ProjectOut])
def get_projects(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role in ["admin", "secretary"]:
        return db.query(models.Project).all()
    # משתמש רגיל רואה רק פרויקטים שיש לו בהם משימות משויכות
    return (
        db.query(models.Project)
        .join(models.Task)
        .filter(models.Task.user_id == current_user.id)
        .distinct()
        .all()
    )


@app.get("/projects/{project_id}", response_model=schemas.ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="הפרויקט לא נמצא")
    if current_user.role == "user":
        has_task = db.query(models.Task).filter(
            models.Task.project_id == project_id,
            models.Task.user_id == current_user.id
        ).first()
        if not has_task:
            raise HTTPException(status_code=403, detail="אין הרשאה לצפות בפרויקט זה")
    return project


# ---------- Tasks (דורש JWT) ----------
@app.post("/tasks", response_model=schemas.TaskOut, status_code=201)
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "secretary":
        raise HTTPException(status_code=403, detail="למזכיר יש הרשאת קריאה בלבד")

    task_data = task.model_dump()
    if current_user.role == "user":
        # משתמש רגיל יכול ליצור משימות רק עבור עצמו
        if task_data.get("user_id") is not None and task_data["user_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="אין הרשאה לשייך משימה למשתמש אחר")
        task_data["user_id"] = current_user.id

    if task_data.get("user_id") is not None:
        if not db.query(models.User).filter(models.User.id == task_data["user_id"]).first():
            raise HTTPException(status_code=404, detail="המשתמש המשויך לא נמצא")
    if task_data.get("project_id") is not None:
        if not db.query(models.Project).filter(models.Project.id == task_data["project_id"]).first():
            raise HTTPException(status_code=404, detail="הפרויקט המשויך לא נמצא")

    new_task = models.Task(**task_data)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@app.get("/tasks", response_model=list[schemas.TaskOut])
def get_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role in ["admin", "secretary"]:
        return db.query(models.Task).all()
    return db.query(models.Task).filter(models.Task.user_id == current_user.id).all()


@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="המשימה לא נמצאה")
    if current_user.role == "user" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לצפות במשימה של משתמש אחר")
    return task


@app.put("/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(
    task_id: int,
    updated_task: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "secretary":
        raise HTTPException(status_code=403, detail="למזכיר יש הרשאת קריאה בלבד")

    task_query = db.query(models.Task).filter(models.Task.id == task_id)
    task = task_query.first()
    if not task:
        raise HTTPException(status_code=404, detail="המשימה לא נמצאה")

    if current_user.role == "user" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לעדכן משימה של משתמש אחר")

    update_data = updated_task.model_dump(exclude_unset=True)
    if current_user.role == "user" and "user_id" in update_data and update_data["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה להעביר משימה למשתמש אחר")

    if update_data.get("user_id") is not None:
        if not db.query(models.User).filter(models.User.id == update_data["user_id"]).first():
            raise HTTPException(status_code=404, detail="המשתמש החדש לא נמצא")
    if update_data.get("project_id") is not None:
        if not db.query(models.Project).filter(models.Project.id == update_data["project_id"]).first():
            raise HTTPException(status_code=404, detail="הפרויקט החדש לא נמצא")

    task_query.update(update_data, synchronize_session=False)
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "secretary":
        raise HTTPException(status_code=403, detail="למזכיר יש הרשאת קריאה בלבד")

    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="המשימה לא נמצאה")
    if current_user.role == "user" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה למחוק משימה של משתמש אחר")

    db.delete(task)
    db.commit()
    return {"message": "המשימה נמחקה"}


# ---------- Comments (דורש JWT) ----------
@app.post("/comments", response_model=schemas.CommentOut, status_code=201)
def create_comment(
    comment: schemas.CommentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "secretary":
        raise HTTPException(status_code=403, detail="למזכיר יש הרשאת קריאה בלבד")

    task = db.query(models.Task).filter(models.Task.id == comment.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="המשימה לא נמצאה")

    if current_user.role == "user" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה להגיב על משימה שאינה שלך")

    new_comment = models.Comment(
        content=comment.content,
        task_id=comment.task_id,
        user_id=current_user.id  # נלקח אוטומטית מהטוקן
    )
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)
    return new_comment


@app.get("/comments", response_model=list[schemas.CommentOut])
def get_comments(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role in ["admin", "secretary"]:
        return db.query(models.Comment).all()
    return db.query(models.Comment).filter(models.Comment.user_id == current_user.id).all()


@app.delete("/comments/{comment_id}")
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "secretary":
        raise HTTPException(status_code=403, detail="למזכיר יש הרשאת קריאה בלבד")

    comment = db.query(models.Comment).filter(models.Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="ההערה לא נמצאה")
    if current_user.role == "user" and comment.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה למחוק הערה של משתמש אחר")

    db.delete(comment)
    db.commit()
    return {"message": "ההערה נמחקה"}