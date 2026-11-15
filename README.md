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
