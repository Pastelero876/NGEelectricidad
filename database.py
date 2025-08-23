from __future__ import annotations

import sqlite3
from typing import List, Dict, Optional

from models import Client, Job


def connect(path: str = "empresa.db") -> sqlite3.Connection:
    """Crea o abre la base de datos y devuelve una conexión."""

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    _create_tables(conn)
    return conn


def _create_tables(conn: sqlite3.Connection) -> None:
    """Crea las tablas necesarias si no existen."""

    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT,
                phone TEXT,
                email TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER REFERENCES clients(id),
                description TEXT NOT NULL,
                cost REAL NOT NULL,
                status TEXT NOT NULL
            )
            """
        )


def add_client(conn: sqlite3.Connection, name: str, address: str, phone: str, email: str) -> int:
    """Inserta un nuevo cliente y devuelve su ID."""

    with conn:
        cur = conn.execute(
            "INSERT INTO clients(name, address, phone, email) VALUES (?,?,?,?)",
            (name, address, phone, email),
        )
    return cur.lastrowid


def get_clients(conn: sqlite3.Connection) -> List[Client]:
    """Recupera todos los clientes."""

    cur = conn.execute("SELECT * FROM clients ORDER BY name")
    return [Client(**row) for row in cur.fetchall()]


def update_client(
    conn: sqlite3.Connection,
    client_id: int,
    name: str,
    address: str,
    phone: str,
    email: str,
) -> None:
    """Actualiza los datos de un cliente existente."""

    with conn:
        conn.execute(
            "UPDATE clients SET name = ?, address = ?, phone = ?, email = ? WHERE id = ?",
            (name, address, phone, email, client_id),
        )


def delete_client(conn: sqlite3.Connection, client_id: int) -> None:
    """Elimina un cliente y sus trabajos asociados."""

    with conn:
        conn.execute("DELETE FROM jobs WHERE client_id = ?", (client_id,))
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))


def add_job(
    conn: sqlite3.Connection,
    client_id: int,
    description: str,
    cost: float,
    status: str = "pendiente",
) -> int:
    """Registra un nuevo trabajo."""

    with conn:
        cur = conn.execute(
            "INSERT INTO jobs(client_id, description, cost, status) VALUES (?,?,?,?)",
            (client_id, description, cost, status),
        )
    return cur.lastrowid


def get_jobs(conn: sqlite3.Connection) -> List[Dict[str, object]]:
    """Devuelve trabajos con el nombre del cliente asociado."""

    cur = conn.execute(
        """
        SELECT jobs.id, clients.name as client_name, description, cost, status
        FROM jobs JOIN clients ON clients.id = jobs.client_id
        ORDER BY jobs.id
        """
    )
    return [dict(row) for row in cur.fetchall()]


def get_job(conn: sqlite3.Connection, job_id: int) -> Job | None:
    """Obtiene un trabajo concreto por su ID."""

    cur = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cur.fetchone()
    return Job(**row) if row else None


def update_job(
    conn: sqlite3.Connection,
    job_id: int,
    description: str,
    cost: float,
    status: str,
    client_id: Optional[int] = None,
) -> None:
    """Modifica un trabajo registrado."""

    with conn:
        if client_id is None:
            conn.execute(
                "UPDATE jobs SET description = ?, cost = ?, status = ? WHERE id = ?",
                (description, cost, status, job_id),
            )
        else:
            conn.execute(
                """
                UPDATE jobs
                   SET description = ?, cost = ?, status = ?, client_id = ?
                 WHERE id = ?
                """,
                (description, cost, status, client_id, job_id),
            )


def delete_job(conn: sqlite3.Connection, job_id: int) -> None:
    """Borra un trabajo por su identificador."""

    with conn:
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))


def jobs_for_client(conn: sqlite3.Connection, client_id: int) -> List[Job]:
    """Trabajos asociados a un cliente concreto."""

    cur = conn.execute(
        "SELECT * FROM jobs WHERE client_id = ? ORDER BY id", (client_id,)
    )
    return [Job(**row) for row in cur.fetchall()]


def search_clients(conn: sqlite3.Connection, text: str) -> List[Client]:
    """Busca clientes por coincidencia parcial."""

    like = f"%{text}%"
    cur = conn.execute(
        "SELECT * FROM clients WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY name",
        (like, like, like),
    )
    return [Client(**row) for row in cur.fetchall()]


def search_jobs(conn: sqlite3.Connection, text: str) -> List[Dict[str, object]]:
    """Busca trabajos por descripción o cliente."""

    like = f"%{text}%"
    cur = conn.execute(
        """
        SELECT jobs.id, clients.name as client_name, description, cost, status
          FROM jobs JOIN clients ON clients.id = jobs.client_id
         WHERE description LIKE ? OR clients.name LIKE ?
         ORDER BY jobs.id
        """,
        (like, like),
    )
    return [dict(row) for row in cur.fetchall()]


def get_stats(conn: sqlite3.Connection) -> Dict[str, float]:
    """Estadísticas agregadas de clientes y trabajos."""

    cur = conn.execute("SELECT COUNT(*) FROM clients")
    total_clients = cur.fetchone()[0]

    cur = conn.execute("SELECT COUNT(*) FROM jobs")
    total_jobs = cur.fetchone()[0]

    cur = conn.execute("SELECT IFNULL(SUM(cost), 0) FROM jobs")
    total_revenue = cur.fetchone()[0]

    cur = conn.execute(
        "SELECT IFNULL(SUM(cost), 0) FROM jobs WHERE status != 'completado'"
    )
    pending = cur.fetchone()[0]

    return {
        "clients": total_clients,
        "jobs": total_jobs,
        "revenue": total_revenue,
        "pending": pending,
    }
