"""
Post model module
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from flask_restx import fields

from .. import api


@dataclass
class Post:
    """Post data class representing a ..."""
    id: int
    title: str
    description: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert Post to dictionary"""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description
        }


# In-memory storage for posts
post_array: List[Post] = []
next_id: int = 1


# Flask-RestX model for post schema validation and documentation
post_model = api.model("PostModel", {
    "id": fields.Integer(readOnly=True, description="Post identifier"),
    "title": fields.String(required=True, description="Post title"),
    "description": fields.String(required=True, description="Post content"),
})


def get_all_posts() -> List[Post]:
    """
    Get all posts

    Returns:
        List[Post]: List of all posts
    """
    return post_array


def get_post_by_id(post_id: int) -> Optional[Post]:
    """
    Get a post by ID

    Args:
        post_id (int): Post ID to look for

    Returns:
        Optional[Post]: Post if found, None otherwise
    """
    return next((post for post in post_array if post.id == post_id), None)


def create_post(title: str, description: str) -> Post:
    """
    Create a new post

    Args:
        title (str): Post title
        description (str): Post description

    Returns:
        Post: Newly created post
    """
    global next_id
    post = Post(id=next_id, title=title, description=description)
    post_array.append(post)
    next_id += 1
    return post


def update_post(post_id: int, title: str, description: str) -> Optional[Post]:
    """
    Update an existing post

    Args:
        post_id (int): ID of post to update
        title (str): New title
        description (str): New description

    Returns:
        Optional[Post]: Updated post if found, None otherwise
    """
    post = get_post_by_id(post_id)
    if post:
        post.title = title
        post.description = description
        return post
    return None


def delete_post(post_id: int) -> bool:
    """
    Delete a post by ID

    Args:
        post_id (int): ID of post to delete

    Returns:
        bool: True if post was deleted, False otherwise
    """
    global post_array
    post = get_post_by_id(post_id)
    if post:
        post_array = [p for p in post_array if p.id != post_id]
        return True
    return False
