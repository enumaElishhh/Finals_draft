# AlaWabalo API Documentation

Base URL: `http://127.0.0.1:8000`. All routes start with `/api`. Data is JSON.
Try it live at `/docs`.

## Authentication

1. Call **register** or **login**. You get an `access_token`.
2. Send it on every other request:
   `Authorization: Bearer <access_token>`
3. **logout** makes the token stop working.

Passwords are never saved. Only a salted hash is saved.

## Authorization rules

| Rule | If broken |
| --- | --- |
| You must be logged in (except register and login) | 401 |
| A post set to "only me" can only be seen by its author | 404 |
| A private profile shows only the name to other people | `hidden: true` |
| You can delete only your own posts and comments | 403 |

## Status codes

| Code | Meaning |
| --- | --- |
| 200 | OK |
| 201 | Created |
| 204 | Done, nothing to send back |
| 401 | Not logged in, or wrong password |
| 403 | Logged in, but not allowed |
| 404 | Not found (or you may not see it) |
| 409 | Username already taken |
| 422 | Data is not valid (short password, wrong topic...) |
| 429 | Too many tries (login and register: 5 per minute) |

Errors look like `{ "detail": "Wrong username or password." }`.

## Endpoints

### Auth

| Method | Route | Body | Result |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | `{"username","password","display_name"}` | 201 token + user |
| POST | `/api/auth/login` | `{"username","password"}` | 200 token + user |
| POST | `/api/auth/logout` | none | 204 |
| GET | `/api/auth/me` | none | 200 user |

Username: 3-20 letters, numbers or `_`. Password: at least 8 characters.

Example response of register and login:
```json
{ "access_token": "k3J...", "user": { "id": 1, "username": "juan_dc", "display_name": "Juan",
  "bio": "", "is_private": false, "created_at": 1797794710028 } }
```

### Users

| Method | Route | Body | Result |
| --- | --- | --- | --- |
| GET | `/api/users/{username}` | none | 200 profile with `posts` and `comments` |
| PUT | `/api/users/me` | `{"display_name","bio","is_private"}` | 200 user |
| DELETE | `/api/users/me` | none | 204 (also deletes my posts and comments) |

### Posts

Topics: General, Privacy, Tech, Art, Music, Life, Questions.

| Method | Route | Body | Result |
| --- | --- | --- | --- |
| GET | `/api/posts?topic=Tech` | none | 200 list (topic is optional) |
| POST | `/api/posts` | `{"topic","title","body","audience"}` | 201 post |
| GET | `/api/posts/{id}` | none | 200 post |
| DELETE | `/api/posts/{id}` | none | 204 (owner only) |
| POST | `/api/posts/{id}/vote` | `{"value": 1}` or `{"value": -1}` | 200 post |

`audience` is `"everyone"` or `"me"`. Voting the same way twice removes your vote.

Post example:
```json
{ "id": 1, "author_id": 1, "author_username": "juan_dc", "topic": "Tech", "title": "Hello",
  "body": "first post", "audience": "everyone", "created_at": 1797794710028,
  "score": 1, "my_vote": 1, "comment_count": 2 }
```

### Comments

| Method | Route | Body | Result |
| --- | --- | --- | --- |
| GET | `/api/posts/{id}/comments` | none | 200 list |
| POST | `/api/posts/{id}/comments` | `{"text"}` | 201 comment |
| DELETE | `/api/comments/{id}` | none | 204 (owner only) |

## Testing with Postman

1. Import `docs/AlaWabalo.postman_collection.json`.
2. Run **Register** or **Login**. The token is saved by itself.
3. Run the other requests from top to bottom.
