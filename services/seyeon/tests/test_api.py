"""
Tests for Seyeon API endpoints
"""
import json
import pytest
from app import create_app
from app.api.models.post import post_array, next_id


@pytest.fixture
def client():
    """Create test client for API testing"""
    app = create_app('testing')
    with app.test_client() as client:
        yield client


@pytest.fixture
def reset_data():
    """Reset the post data before each test"""
    global post_array, next_id
    post_array.clear()
    next_id = 1
    yield
    post_array.clear()
    next_id = 1


def test_root_endpoint(client):
    """Test the root endpoint"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Welcome to the Seyeon API!' in response.data


def test_get_all_posts_empty(client, reset_data):
    """Test getting all posts when there are none"""
    response = client.get('/api/posts/')
    assert response.status_code == 200
    assert response.json == []


def test_create_post(client, reset_data):
    """Test creating a new post"""
    response = client.post(
        '/api/posts/',
        data={'title': 'Test Post', 'description': 'Test Description'}
    )
    assert response.status_code == 201
    assert response.json['id'] == 1
    assert response.json['title'] == 'Test Post'
    assert response.json['description'] == 'Test Description'


def test_get_all_posts(client, reset_data):
    """Test getting all posts"""
    # Create two posts
    client.post(
        '/api/posts/',
        data={'title': 'First Post', 'description': 'First Description'}
    )
    client.post(
        '/api/posts/',
        data={'title': 'Second Post', 'description': 'Second Description'}
    )

    # Get all posts
    response = client.get('/api/posts/')
    assert response.status_code == 200
    assert len(response.json) == 2
    assert response.json[0]['title'] == 'First Post'
    assert response.json[1]['title'] == 'Second Post'


def test_get_post_by_id(client, reset_data):
    """Test getting a post by ID"""
    # Create a post
    create_response = client.post(
        '/api/posts/',
        data={'title': 'Test Post', 'description': 'Test Description'}
    )
    post_id = create_response.json['id']

    # Get the post by ID
    response = client.get(f'/api/posts/{post_id}')
    assert response.status_code == 200
    assert response.json['id'] == post_id
    assert response.json['title'] == 'Test Post'
    assert response.json['description'] == 'Test Description'


def test_get_post_not_found(client, reset_data):
    """Test getting a post that doesn't exist"""
    response = client.get('/api/posts/999')
    assert response.status_code == 404


def test_update_post(client, reset_data):
    """Test updating a post"""
    # Create a post
    create_response = client.post(
        '/api/posts/',
        data={'title': 'Original Title', 'description': 'Original Description'}
    )
    post_id = create_response.json['id']

    # Update the post
    update_response = client.put(
        f'/api/posts/{post_id}',
        data={'title': 'Updated Title', 'description': 'Updated Description'}
    )
    assert update_response.status_code == 200
    assert update_response.json['id'] == post_id
    assert update_response.json['title'] == 'Updated Title'
    assert update_response.json['description'] == 'Updated Description'

    # Verify the update
    get_response = client.get(f'/api/posts/{post_id}')
    assert get_response.json['title'] == 'Updated Title'
    assert get_response.json['description'] == 'Updated Description'


def test_update_post_not_found(client, reset_data):
    """Test updating a post that doesn't exist"""
    response = client.put(
        '/api/posts/999',
        data={'title': 'Updated Title', 'description': 'Updated Description'}
    )
    assert response.status_code == 404


def test_delete_post(client, reset_data):
    """Test deleting a post"""
    # Create a post
    create_response = client.post(
        '/api/posts/',
        data={'title': 'Test Post', 'description': 'Test Description'}
    )
    post_id = create_response.json['id']

    # Delete the post
    delete_response = client.delete(f'/api/posts/{post_id}')
    assert delete_response.status_code == 204

    # Verify the post is gone
    get_response = client.get(f'/api/posts/{post_id}')
    assert get_response.status_code == 404

    # Verify the posts array is empty
    all_posts_response = client.get('/api/posts/')
    assert all_posts_response.json == []


def test_delete_post_not_found(client, reset_data):
    """Test deleting a post that doesn't exist"""
    response = client.delete('/api/posts/999')
    assert response.status_code == 404


def test_swagger_documentation(client):
    """Test that the Swagger documentation is accessible"""
    response = client.get('/api/swagger')
    assert response.status_code == 200
    assert b'swagger' in response.data
