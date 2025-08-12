
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from app import create_app, db
from flask_migrate import Migrate

# Get config name from environment or default to 'dev'
config_name = os.getenv('FLASK_CONFIG', 'dev')

# Create app instance
app = create_app(config_name)

# Initialize Migrate with app and db
migrate = Migrate(app, db)

@app.shell_context_processor
def make_shell_context():
    return dict(app=app, db=db)

if __name__ == '__main__':
    # The host must be set to 0.0.0.0 to be accessible from outside the container
    app.run(host='0.0.0.0', port=5000, debug=True)
