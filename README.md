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

![Dashboard](docs/dashboard.png)

![Post list](docs/post-list.jpg)

![Post edit](docs/post-edit.jpg)

![User list](docs/user-list.jpg)
