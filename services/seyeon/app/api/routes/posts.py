"""
Routes for Seyeon
"""
from flask import request
from flask_restx import Namespace, Resource, reqparse

from ..models.post import (
    post_model,
    get_all_posts,
    get_post_by_id,
    create_post,
    update_post,
    delete_post
)

ns = Namespace('posts', description='Seyeon post operations')

post_parser = reqparse.RequestParser()
post_parser.add_argument("title", type=str, required=True, help="Post title")
post_parser.add_argument("description", type=str, required=True, help="Post content")


@ns.route('/')
class PostList(Resource):
    """Resource for collection of posts"""

    @ns.doc('list_posts')
    @ns.marshal_list_with(post_model)
    def get(self):
        """Get all posts"""
        return get_all_posts()

    @ns.doc('create_post')
    @ns.expect(post_parser)
    @ns.marshal_with(post_model, code=201)
    def post(self):
        """Create a new post"""
        args = post_parser.parse_args()
        post = create_post(title=args["title"], description=args["description"])
        return post, 201


@ns.route('/<int:post_id>')
@ns.response(404, 'Post not found')
@ns.param('post_id', 'The post identifier')
class PostItem(Resource):
    """Resource for individual post"""

    @ns.doc('get_post')
    @ns.marshal_with(post_model)
    def get(self, post_id):
        """Get a post by ID"""
        post = get_post_by_id(post_id)
        if post is None:
            ns.abort(404, f"Post with id {post_id} not found")
        return post

    @ns.doc('update_post')
    @ns.expect(post_parser)
    @ns.marshal_with(post_model)
    def put(self, post_id):
        """Update a post"""
        args = post_parser.parse_args()
        post = update_post(
            post_id=post_id,
            title=args["title"],
            description=args["description"]
        )
        if post is None:
            ns.abort(404, f"Post with id {post_id} not found")
        return post

    @ns.doc('delete_post')
    @ns.response(204, 'Post deleted')
    def delete(self, post_id):
        """Delete a post"""
        success = delete_post(post_id)
        if not success:
            ns.abort(404, f"Post with id {post_id} not found")
        return '', 204
