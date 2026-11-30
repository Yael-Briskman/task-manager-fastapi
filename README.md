# Task Manager API

מערכת לניהול משימות, פרויקטים, משתמשים והערות הבנויה עם FastAPI, SQLAlchemy, PostgreSQL ו-Alembic, וכוללת מנגנון אימות והרשאות מבוסס JWT.

## דרישות מוקדמות
* Python 3.10+
* PostgreSQL

## התקנה והרצה

1. **שיבוט הפרויקט והקמת סביבה וירטואלית:**
```bash
git clone https://github.com/Yael-Briskman/task-manager-fastapi.git
cd task-manager-fastapi
python -m venv .venv
.venv\Scripts\activate
```

2. **התקנת חבילות:**
```bash
pip install -r requirements.txt
```

3. **הגדרת משתני סביבה:**
יש ליצור קובץ `.env` בתיקייה הראשית לפי הדוגמה הבאה:
```env
DATABASE_URL=postgresql+psycopg://<user>:<password>@localhost:5432/task_db
SECRET_KEY=<your_secret_key>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

4. **הרצת מיגרציות למסד הנתונים:**
```bash
alembic upgrade head
```

5. **הפעלת השרת:**
```bash
uvicorn main:app --reload
```
לאחר ההפעלה, ניתן לגשת לתיעוד ה-API בכתובת: `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)`

## אימות והרשאות (JWT & Roles)

* **הרשמה והתחברות:** יש להירשם דרך `POST /register` (ברירת המחדל היא תפקיד `user`), ולאחר מכן להתחבר דרך `POST /login` כדי לקבל `access_token`.
* **שליחת בקשות מאומתות:** ב-Swagger יש ללחוץ על כפתור **Authorize** ולהזין את פרטי המשתמש, או לשלוח בכותרת הבקשה (Header): `Authorization: Bearer <access_token>`.

### תפקידים במערכת
* **`admin`** – גישה מלאה לכל הפעולות והנתונים במערכת.
* **`secretary`** – הרשאת קריאה (`GET`) לכל הנתונים במערכת ללא אפשרות יצירה, עדכון או מחיקה.
* **`user`** – גישה (קריאה וכתיבה) לנתונים המשויכים למשתמש עצמו בלבד.
