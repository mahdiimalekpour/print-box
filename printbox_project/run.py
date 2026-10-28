from app import create_app

app = create_app()

if __name__ == '__main__':
    # روشن کردن سرور در حالت دیباگ (برای توسعه) روی پورت 5000
    app.run(debug=True, port=5000)