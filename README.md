# AlaWabalo (final project)

A small Reddit-style community site that respects privacy.
The midterm frontend (HTML, CSS, JavaScript) now talks to a **FastAPI** server that handles **authentication**, **authorization** and the database.

## Run it

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

* Website: http://127.0.0.1:8000
* API documentation (Swagger): http://127.0.0.1:8000/docs

You can also open the pages with VS Code Live Server (port 5500). The server must still be running.

## What each part is for

| Word | Meaning | In this project |
| --- | --- | --- |
| FastAPI | Python tool that builds the server | `backend/app/` |
| Authentication | "Who are you?" | Register and login give a token, sent as `Authorization: Bearer <token>` |
| Authorization | "What may you do?" | "Only me" posts are hidden, private profiles are hidden, you can delete only your own posts and comments |
| Documentation | Guide for using the API | `/docs` page, `docs/API_DOCUMENTATION.md`, Postman collection |

## Folders

```
index.html, pages/       the pages
src/css/style.css        styles (unchanged)
src/js/api.js            talks to the server (axios)
src/js/main.js           draws the pages
assets/img/logo.svg
docs/                    API_DOCUMENTATION.md and the Postman collection
backend/
  requirements.txt
  app/
    main.py              starts the app, CORS, rate limit
    database.py          SQLite connection
    models.py            database tables
    security.py          password hashing, tokens, login check
    routers/
      auth.py            register, login, logout, me
      users.py           profile, edit, delete account
      posts.py           posts, votes, comments
```

## Used from the slides

| Slide topic | Where |
| --- | --- |
| REST, GET/POST/PUT/DELETE, status codes (api.pptx) | every route |
| Authorization header (api.pptx) | token login |
| Request body (api.pptx) | the classes like `PostIn` in the routers |
| `lifespan` start-up, SQLModel `Session` (api.pptx) | `main.py`, `database.py`, `models.py` |
| Postman (api.pptx) | `docs/AlaWabalo.postman_collection.json` |
| `APIRouter` (intro_to_security.pptx) | `backend/app/routers/` |
| Hashing passwords (intro_to_security.pptx) | `security.py` |
| Rate limiting with slowapi (intro_to_security.pptx) | `security.py`, used on login and register |
| CORS (intro_to_security.pptx) | `main.py` |
| axios (intro_to_security.pptx) | `src/js/api.js` |
