Task Manager API

מערכת לניהול משימות, פרויקטים, משתמשים והערות הבנויה עם FastAPI, SQLAlchemy, PostgreSQL ו-Alembic, וכוללת מנגנון אימות והרשאות מבוסס JWT.

דרישות מוקדמות

Python 3.10+

PostgreSQL

התקנה והרצה

שיבוט הפרויקט והקמת סביבה וירטואלית:

git clone <repository-url>
cd task-manager-fastapi-main
python -m venv .venv
.venv\Scripts\activate


התקנת חבילות:

pip install -r requirements.txt


הגדרת משתני סביבה:
יש ליצור קובץ .env בתיקייה הראשית לפי הדוגמה הבאה:

DATABASE_URL=postgresql+psycopg://<username>:<password>@localhost:5432/task_db
SECRET_KEY=<your_secret_key>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30


הרצת מיגרציות למסד הנתונים:

alembic upgrade head


הפעלת השרת:

uvicorn main:app --reload


לאחר ההפעלה, ניתן לגשת לתיעוד ה-API בכתובת: http://127.0.0.1:8000/docs

אימות והרשאות (JWT & Roles)

הרשמה והתחברות: יש להירשם דרך POST /register (ברירת המחדל היא תפקיד user), ולאחר מכן להתחבר דרך POST /login כדי לקבל access_token.

שליחת בקשות מאומתות: ב-Swagger יש ללחוץ על כפתור Authorize ולהזין את פרטי המשתמש, או לשלוח בכותרת הבקשה (Header):
Authorization: Bearer <access_token>

תפקידים במערכת

admin – גישה מלאה לכל הפעולות והנתונים במערכת.

secretary – הרשאת קריאה (GET) לכל הנתונים במערכת ללא אפשרות יצירה, עדכון או מחיקה.

user – גישה (קריאה וכתיבה) לנתונים המשויכים למשתמש עצמו בלבד.