from app.db import SessionLocal
from app.config_logs import setup_logging
from app import models

logger = setup_logging()
db = SessionLocal()

try:
    airports = db.query(models.Airport).all()
    flights = db.query(models.Flight).all()
    users = db.query(models.User).all()

    logger.info(
        "Inspeccion de base de datos completada | aeropuertos=%s | vuelos=%s | usuarios=%s",
        len(airports),
        len(flights),
        len(users),
    )
finally:
    db.close()