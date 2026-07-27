from collections.abc import Callable
from sqlalchemy.orm import Session


SeederFunction = Callable[[Session], None]