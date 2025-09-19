FROM python:3.10.18-slim
ENV PYTHONUNBUFFERED 1
WORKDIR /app
COPY . /app/
RUN pip install -r requirements.txt
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "griffin.wsgi:application"]
