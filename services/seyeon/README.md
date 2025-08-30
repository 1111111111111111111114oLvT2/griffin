# Blog API

A RESTful API for managing market analysis, built with Flask and flask-restx.

## Project Structure

This project follows a well-organized, modular structure:

```
seyeon-api/
├── app/                    # Main application package
│   ├── api/                # API module
│   │   ├── models/         # Data models
│   │   └── routes/         # API endpoints
│   ├── services/           # API services
│   └── settings/           # Configuration settings
├── tests/                  # Test directory
├── requirements.txt        # Project dependencies
├── main.py                 # Application entry point
└── README.md               # Project documentation
```

## Features

- RESTful API for seyeon market analysis implementation (CRUD operations)
- Swagger documentation
- Modular project structure
- Comprehensive test suite

## Installation

1. Navigate to the project directory:
   ```bash
   cd seyeon
   ```

2. Create and activate a virtual environment (one is already created as "myenv"):
   ```bash
   # If using the existing virtual environment:
   source myenv/bin/activate  # On Windows: myenv\Scripts\activate

   # Or create a new one:
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Start the development server:

```bash
python main.py
```

The API will be available at http://localhost:5000 or http://127.0.0.1:5000

For development and debugging, you can also run:
```bash
export FLASK_APP=main.py
export FLASK_DEBUG=1
flask run
```

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/posts/` | Get all posts |
| POST | `/api/posts/` | Create a new post |
| GET | `/api/posts/<id>` | Get a specific post |
| PUT | `/api/posts/<id>` | Update a post |
| DELETE | `/api/posts/<id>` | Delete a post |

## API Documentation (Swagger)

This project uses Swagger to provide interactive API documentation.

To access the Swagger UI:
1. Start the application as described above
2. Open your browser and navigate to: http://127.0.0.1:5000/api/swagger

The Swagger interface allows you to:
- View all available endpoints
- See required parameters and response formats
- Test API endpoints directly from the browser
- Download API specifications in various formats

## Running Tests

Execute the test suite:

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest tests/test_api.py
```

## Data Model

Posts are stored in memory using the following structure:

```python
{
    "id": int,
    "title": str,
    "description": str
}
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit your changes: `git commit -m 'Add feature'`
4. Push to the branch: `git push origin feature-name`
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Project Structure Explanation

The project follows a modular design pattern:

- **app/**: Main application package
  - **__init__.py**: Initializes the Flask application using the factory pattern
  - **config.py**: Contains different configuration classes for various environments
  - **api/**: API module
    - **__init__.py**: Initializes the API and Blueprint
    - **models/**: Data models and business logic
    - **routes/**: API endpoints and request handling

This structure separates concerns, making the codebase maintainable, testable, and scalable.
