import time
import uuid
from fastapi import FastAPI, Depends, Request, Response
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.client_events import ClientEvent, log_client_event
from backend.app.config_logs import request_id_context, setup_logging
from backend.app.auth import router as auth_router
from backend.app.algorithms.route_opt import compute_route
from backend.app.db import Base, engine, get_db
import backend.app.models as models

logger = setup_logging()

app = FastAPI()

app.include_router(auth_router)

# Crear tablas en el arranque
Base.metadata.create_all(bind=engine)


@app.middleware("http")
async def log_http_request(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    context_token = request_id_context.set(request_id)
    started = time.perf_counter()
    response = None

    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        logger.exception(
            "Peticion HTTP fallida | metodo=%s | ruta=%s",
            request.method,
            request.url.path,
        )
        raise
    finally:
        duration_ms = (time.perf_counter() - started) * 1000
        if response is not None:
            status_code = response.status_code
            message = (
                "Peticion HTTP completada | metodo=%s | ruta=%s "
                "| estado=%s | duracion_ms=%.2f"
            )
            if status_code >= 500:
                logger.error(
                    message,
                    request.method,
                    request.url.path,
                    status_code,
                    duration_ms,
                )
            elif status_code >= 400:
                logger.warning(
                    message,
                    request.method,
                    request.url.path,
                    status_code,
                    duration_ms,
                )
            else:
                logger.info(
                    message,
                    request.method,
                    request.url.path,
                    status_code,
                    duration_ms,
                )
        request_id_context.reset(context_token)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------- MODELOS DE PETICIÓN --------

class RouteRequest(BaseModel):
    origin: str
    destinations: list[str]


class AirportCreate(BaseModel):
    code: str
    name: str
    city: str
    country: str


class FlightCreate(BaseModel):
    flight_number: str
    origin_airport_id: int
    destination_airport_id: int
    departure_time: datetime
    arrival_time: datetime
    price: float
    airline: str
    available_seats: int


# -------- ENDPOINTS --------

@app.get("/")
def root():
    logger.info("Comprobacion de disponibilidad solicitada")
    return {"message": "API funcionando"}


@app.post("/client-events", status_code=204)
def receive_client_event(event: ClientEvent):
    log_client_event(logger, event)
    return Response(status_code=204)


@app.post("/route")
def route(req: RouteRequest, db: Session = Depends(get_db)):
    logger.info(
        "Búsqueda de ruta | origen=%s | destinos=%s",
        req.origin,
        req.destinations,
    )

    try:
        result = compute_route(req.origin, req.destinations, db)

        logger.info(
            "Cálculo de ruta finalizado | origen=%s | destinos=%s | resultados=%s",
            req.origin,
            req.destinations,
            len(result.get("results", [])),
        )

        return result

    except Exception:
        logger.exception(
            "Error al calcular la ruta | origen=%s | destinos=%s",
            req.origin,
            req.destinations,
        )
        raise

# -------- AEROPUERTOS --------

@app.get("/airports")
def get_airports(db: Session = Depends(get_db)):
    airports = db.query(models.Airport).all()
    logger.info("Consulta de aeropuertos completada | resultados=%s", len(airports))
    return airports


@app.post("/airports")
def create_airport(airport: AirportCreate, db: Session = Depends(get_db)):
    new_airport = models.Airport(**airport.dict())
    db.add(new_airport)
    db.commit()
    db.refresh(new_airport)
    logger.info("Aeropuerto creado | codigo=%s", new_airport.code)
    return new_airport


# -------- VUELOS --------

@app.get("/flights")
def get_flights(db: Session = Depends(get_db)):
    flights = db.query(models.Flight).all()
    logger.info("Consulta de vuelos completada | resultados=%s", len(flights))
    return flights


@app.post("/flights")
def create_flight(flight: FlightCreate, db: Session = Depends(get_db)):
    new_flight = models.Flight(**flight.dict())
    db.add(new_flight)
    db.commit()
    db.refresh(new_flight)
    logger.info("Vuelo creado | numero=%s", new_flight.flight_number)
    return new_flight
    