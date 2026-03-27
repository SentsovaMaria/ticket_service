# Используем легкий образ Python
FROM python:3.11-slim

# Устанавливаем рабочую директорию(создаем папку внутри контейнера)
WORKDIR /app

# Запрещаем Python писать файлы мусорные файлы .pyc (кэш), они нам в контейнере не нужны».
ENV PYTHONDONTWRITEBYTECODE 1
# Выводи логи в консоль сразу, не копи их в памяти
ENV PYTHONUNBUFFERED 1

# Устанавливаем системные зависимости для работы с Postgres, 
# которых нет по умолчанию в слим образе
RUN apt-get update && apt-get install -y gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Копируем файл зависимостей и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь проект в контейнер
COPY . .

# Команда для запуска приложения как пакета — это делает пакет importable
CMD ["python", "-m", "app.main"]