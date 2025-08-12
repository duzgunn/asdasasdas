from .. import db
from ..models import User


class UserService:
    @staticmethod
    def get_all_users():
        return User.query.all()

    @staticmethod
    def get_user_by_id(user_id):
        return User.query.get(user_id)

    def create_user(self, data):
        new_user = User(
            username=data['username'],
            password=data['password']
        )
        db.session.add(new_user)
        db.session.commit()
        return new_user

    def update_user(self, user_id, data):
        user = self.get_user_by_id(user_id)
        if user:
            user.username = data.get('username', user.username)
            user.password = data.get('password', user.password)
            db.session.commit()
        return user

    def delete_user(self, user_id):
        user = self.get_user_by_id(user_id)
        if user:
            db.session.delete(user)
            db.session.commit()
        return user
