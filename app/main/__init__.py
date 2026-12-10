from app.main.routes import main
from app.main.career import career
from app.main.search import search
from app.main.regiments import regiments
from app.main.uniforms import uniforms

main.register_blueprint(career)
main.register_blueprint(search)
main.register_blueprint(regiments)
main.register_blueprint(uniforms)
