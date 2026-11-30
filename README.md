# Blog

## Seeding

Fill the database with one command:

```bash
python manage.py seed
python manage.py seed --users 50 --posts 300 --comments 1500
python manage.py seed --clear
```

| Argument | Default | Description |
| --- | --- | --- |
| `--users` | 20 | Number of users to create |
| `--posts` | 100 | Number of posts to create |
| `--comments` | 500 | Number of comments to create |
| `--clear` | off | Delete comments, posts, tags, categories and all users except superusers |

Every seeded user gets the password `password123`.

## Admin

```bash
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/admin/

## Queries

`queries` runs the read queries. Queries 40–44 change rows, so they run only with `--number`. `--sql` prints the SQL Django sent.

```bash
python manage.py queries
python manage.py queries --number 31
python manage.py queries --number 6 --sql
python manage.py queries --number 41
```

```text
#31 categories_with_post_count - 1 SQL query
  Career {'post_count': 16}
  Architecture {'post_count': 15}
  Django {'post_count': 14}
  Testing {'post_count': 11}
  Python {'post_count': 10}
 (8 rows)

#6 has_drafts - 1 SQL query
 True

#41 publish_old_drafts - 1 SQL query
27
```


After a query that changes data, load a fresh database:

```bash
python manage.py seed --clear
```
![Dashboard](docs/dashboard.png)

![Post list](docs/post-list.jpg)

![Post edit](docs/post-edit.jpg)

![User list](docs/user-list.jpg)

## API

URLs have no trailing slash. A client sends the access token as Authorization: Bearer <access token>. Login and refresh put tokens in response headers, not in the body.

| Method | URL | Who |
| --- | --- | --- |
| POST | /api/auths/v1/users/register | everyone |
| POST | /api/auths/v1/users/login | everyone |
| POST | /api/auths/v1/token/refresh | everyone |
| GET, PATCH | /api/auths/v1/users/me | logged in |
| GET | /api/blog/v1/categories | everyone |
| GET | /api/blog/v1/tags | everyone |
| GET | /api/blog/v1/posts | everyone |
| POST | /api/blog/v1/posts | logged in |
| GET | /api/blog/v1/posts/<id> | everyone; a draft only for its author |
| PATCH | /api/blog/v1/posts/<id> | the author |
| DELETE | /api/blog/v1/posts/<id> | the author or staff |
| GET | /api/blog/v1/posts/<id>/comments | everyone |
| POST | /api/blog/v1/posts/<id>/comments | logged in |

Login answer: the profile is in the body, X-Access-Token and X-Refresh-Token are headers. Refresh sends {"refresh": "..."} and returns the new access token in X-Access-Token.

Seeded users log in with password123.

The Postman collection is docs/blog-api.postman_collection.json.

## Redis and Celery

Redis caches the category and tag lists for 10 minutes and is also the Celery queue. BLOG_REDIS_URL is already read in settings/conf.py.

docker run -d --name blog-redis -p 6379:6379 redis:7
docker exec -it blog-redis redis-cli ping

ping answers PONG. Start the site and the worker in two terminals. On Windows add --pool=solo.

python manage.py migrate
python manage.py seed
python manage.py runserver
celery -A settings worker --loglevel=info --pool=solo

A new comment on someone else's post prints an email in the worker terminal. A comment on your own post does not.
