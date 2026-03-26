# DrWeb File Storage

HTTP-сервис для загрузки, скачивания и удаления файлов с авторизацией (Basic Auth).

## Запуск

```bash
pip install -r requirements.txt
python app.py
```

Сервер запустится на `http://localhost:5000`.

## API

Загрузка файла:
```bash
curl -u admin:admin -F file=@myfile.txt http://localhost:5000/upload
```

Скачивание файла:
```bash
curl http://localhost:5000/download/<hash>
```

Удаление файла:
```bash
curl -u admin:admin -X DELETE http://localhost:5000/delete/<hash>
```
