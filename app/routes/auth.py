"""Authentication routes."""
from flask import Blueprint, request, jsonify
from ..services.auth_service import AuthService
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user.
    ---
    tags:
      - Authentication
    parameters:
      - in: body
        name: body
        schema:
          id: UserRegister
          required:
            - username
            - password
          properties:
            username:
              type: string
              description: The username.
            password:
              type: string
              description: The password.
    responses:
      201:
        description: User created successfully.
      400:
        description: Bad request.
    """
    data = request.get_json()
    user, error = AuthService().register_user(data)
    if error:
        return jsonify({'message': error}), 400
    return jsonify({'message': 'User created successfully.'}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login a user.
    ---
    tags:
      - Authentication
    parameters:
      - in: body
        name: body
        schema:
          id: UserLogin
          required:
            - username
            - password
          properties:
            username:
              type: string
              description: The username.
            password:
              type: string
              description: The password.
    responses:
      200:
        description: Login successful.
        schema:
          id: AuthTokens
          properties:
            access_token:
              type: string
            refresh_token:
              type: string
      401:
        description: Invalid credentials.
    """
    data = request.get_json()
    user = AuthService.find_by_username(data.get('username'))
    if user and user.check_password(data.get('password')):
        # Use string identity to satisfy PyJWT subject validation
        access_token = create_access_token(identity=str(user.id), fresh=True)
        refresh_token = create_refresh_token(identity=str(user.id))
        return jsonify(access_token=access_token, refresh_token=refresh_token), 200
    return jsonify({'message': 'Invalid credentials'}), 401

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout a user by blacklisting their token.
    ---
    tags:
      - Authentication
    security:
      - bearerAuth:
          type: http
          scheme: bearer
          bearerFormat: JWT
    responses:
      200:
        description: Successfully logged out.
      401:
        description: Missing or invalid token.
      500:
        description: Internal server error.
    """
    jti = get_jwt()["jti"]
    response, error = AuthService.logout_user(jti)
    if error:
        return jsonify({"message": error}), 500
    return jsonify(response), 200
