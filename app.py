from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from database import (
    add_client,
    add_job,
    connect,
    delete_client,
    delete_job,
    get_clients,
    get_job,
    get_jobs,
    jobs_for_client,
    search_clients,
    search_jobs,
    update_client,
    update_job,
    get_stats,
)
from invoice import generate_invoice_pdf
from models import Client, Job


class ClientDialog(simpledialog.Dialog):
    def __init__(self, parent: tk.Widget, title: str, client: Client | None = None) -> None:
        self._client = client
        self.result: dict[str, str] | None = None
        super().__init__(parent, title)

    def body(self, master: tk.Frame) -> tk.Widget:
        ttk.Label(master, text="Nombre:").grid(row=0, column=0, sticky=tk.W)
        self.name = ttk.Entry(master)
        self.name.grid(row=0, column=1)

        ttk.Label(master, text="Dirección:").grid(row=1, column=0, sticky=tk.W)
        self.address = ttk.Entry(master)
        self.address.grid(row=1, column=1)

        ttk.Label(master, text="Teléfono:").grid(row=2, column=0, sticky=tk.W)
        self.phone = ttk.Entry(master)
        self.phone.grid(row=2, column=1)

        ttk.Label(master, text="Email:").grid(row=3, column=0, sticky=tk.W)
        self.email = ttk.Entry(master)
        self.email.grid(row=3, column=1)

        if self._client:
            self.name.insert(0, self._client.name)
            self.address.insert(0, self._client.address)
            self.phone.insert(0, self._client.phone)
            self.email.insert(0, self._client.email)
        return self.name

    def apply(self) -> None:  # pragma: no cover - UI logic
        self.result = {
            "name": self.name.get().strip(),
            "address": self.address.get().strip(),
            "phone": self.phone.get().strip(),
            "email": self.email.get().strip(),
        }


class JobDialog(simpledialog.Dialog):
    def __init__(
        self,
        parent: tk.Widget,
        clients: list[Client],
        title: str = "Trabajo",
        job: Job | None = None,
    ) -> None:
        self._clients = clients
        self._job = job
        self.result: dict[str, object] | None = None
        super().__init__(parent, title)

    def body(self, master: tk.Frame) -> tk.Widget:
        ttk.Label(master, text="Cliente:").grid(row=0, column=0, sticky=tk.W)
        self.client_var = tk.StringVar()
        self.client_combo = ttk.Combobox(
            master, textvariable=self.client_var, values=[c.name for c in self._clients]
        )
        self.client_combo.grid(row=0, column=1)

        ttk.Label(master, text="Descripción:").grid(row=1, column=0, sticky=tk.W)
        self.desc = ttk.Entry(master)
        self.desc.grid(row=1, column=1)

        ttk.Label(master, text="Coste:").grid(row=2, column=0, sticky=tk.W)
        self.cost = ttk.Entry(master)
        self.cost.grid(row=2, column=1)

        ttk.Label(master, text="Estado:").grid(row=3, column=0, sticky=tk.W)
        self.status = ttk.Combobox(master, values=["pendiente", "completado"])
        self.status.grid(row=3, column=1)

        if self._job:
            try:
                idx = [c.id for c in self._clients].index(self._job.client_id)
                self.client_combo.current(idx)
            except ValueError:
                pass
            self.desc.insert(0, self._job.description)
            self.cost.insert(0, str(self._job.cost))
            self.status.set(self._job.status)
        else:
            self.client_combo.current(0)
            self.status.set("pendiente")
        return self.client_combo

    def apply(self) -> None:  # pragma: no cover - UI logic
        try:
            cost = float(self.cost.get())
        except ValueError:
            messagebox.showerror("Error", "Coste inválido", parent=self)
            self.result = None
            return
        idx = self.client_combo.current()
        self.result = {
            "client": self._clients[idx],
            "description": self.desc.get().strip(),
            "cost": cost,
            "status": self.status.get() or "pendiente",
        }


class EmpresaApp(tk.Tk):
    """Interfaz gráfica principal de la empresa."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Gestión Empresa Eléctrica S.L.")
        self.geometry("800x500")

        self.conn = connect()

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True)

        self._clientes_tab(notebook)
        self._trabajos_tab(notebook)
        self._summary_tab(notebook)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    def _clientes_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Clientes")

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT)
        self.client_query = tk.StringVar()
        entry = ttk.Entry(search_frame, textvariable=self.client_query)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        entry.bind("<KeyRelease>", lambda _e: self._refresh_clients())

        self.clientes_tree = ttk.Treeview(
            frame,
            columns=("nombre", "direccion", "telefono", "email"),
            show="headings",
        )
        for col, title in zip(
            ("nombre", "direccion", "telefono", "email"),
            ("Nombre", "Dirección", "Teléfono", "Email"),
        ):
            self.clientes_tree.heading(col, text=title)
        self.clientes_tree.pack(fill=tk.BOTH, expand=True)

        btns = ttk.Frame(frame)
        btns.pack(fill=tk.X, pady=5)
        ttk.Button(btns, text="Añadir", command=self._add_client).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btns, text="Editar", command=self._edit_client).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btns, text="Eliminar", command=self._delete_client).pack(
            side=tk.LEFT, padx=5
        )

        self._refresh_clients()

    def _refresh_clients(self) -> None:
        for item in self.clientes_tree.get_children():
            self.clientes_tree.delete(item)
        query = self.client_query.get().strip() if hasattr(self, "client_query") else ""
        data = search_clients(self.conn, query) if query else get_clients(self.conn)
        for c in data:
            self.clientes_tree.insert(
                "",
                tk.END,
                iid=str(c.id),
                values=(c.name, c.address, c.phone, c.email),
            )

    def _add_client(self) -> None:
        dialog = ClientDialog(self, "Nuevo cliente")
        if dialog.result:
            add_client(
                self.conn,
                dialog.result["name"],
                dialog.result["address"],
                dialog.result["phone"],
                dialog.result["email"],
            )
            self._refresh_clients()

    def _edit_client(self) -> None:
        sel = self.clientes_tree.selection()
        if not sel:
            messagebox.showinfo("Clientes", "Seleccione un cliente", parent=self)
            return
        client_id = int(sel[0])
        client = next((c for c in get_clients(self.conn) if c.id == client_id), None)
        if not client:
            return
        dialog = ClientDialog(self, "Editar cliente", client)
        if dialog.result:
            update_client(
                self.conn,
                client_id,
                dialog.result["name"],
                dialog.result["address"],
                dialog.result["phone"],
                dialog.result["email"],
            )
            self._refresh_clients()

    def _delete_client(self) -> None:
        sel = self.clientes_tree.selection()
        if not sel:
            messagebox.showinfo("Clientes", "Seleccione un cliente", parent=self)
            return
        client_id = int(sel[0])
        if messagebox.askyesno("Confirmar", "¿Eliminar cliente seleccionado?", parent=self):
            delete_client(self.conn, client_id)
            self._refresh_clients()

    # ------------------------------------------------------------------
    def _trabajos_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Trabajos")

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT)
        self.job_query = tk.StringVar()
        entry = ttk.Entry(search_frame, textvariable=self.job_query)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        entry.bind("<KeyRelease>", lambda _e: self._refresh_jobs())

        self.trabajos_tree = ttk.Treeview(
            frame,
            columns=("cliente", "descripcion", "coste", "estado"),
            show="headings",
        )
        for col, title in zip(
            ("cliente", "descripcion", "coste", "estado"),
            ("Cliente", "Descripción", "Coste (€)", "Estado"),
        ):
            self.trabajos_tree.heading(col, text=title)
        self.trabajos_tree.pack(fill=tk.BOTH, expand=True)

        btns = ttk.Frame(frame)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Registrar", command=self._add_job).pack(
            side=tk.LEFT, padx=5, pady=5
        )
        ttk.Button(btns, text="Editar", command=self._edit_job).pack(
            side=tk.LEFT, padx=5, pady=5
        )
        ttk.Button(btns, text="Eliminar", command=self._delete_job).pack(
            side=tk.LEFT, padx=5, pady=5
        )
        ttk.Button(btns, text="Factura", command=self._invoice).pack(
            side=tk.LEFT, padx=5, pady=5
        )

        self._refresh_jobs()

    def _refresh_jobs(self) -> None:
        for item in self.trabajos_tree.get_children():
            self.trabajos_tree.delete(item)
        query = self.job_query.get().strip() if hasattr(self, "job_query") else ""
        data = search_jobs(self.conn, query) if query else get_jobs(self.conn)
        for j in data:
            self.trabajos_tree.insert(
                "",
                tk.END,
                iid=str(j["id"]),
                values=(j["client_name"], j["description"], f"{j['cost']:.2f}", j["status"]),
            )

    def _add_job(self) -> None:
        clients = get_clients(self.conn)
        if not clients:
            messagebox.showwarning("Atención", "Registre un cliente primero", parent=self)
            return
        dialog = JobDialog(self, clients, "Nuevo trabajo")
        if dialog.result:
            add_job(
                self.conn,
                dialog.result["client"].id,
                dialog.result["description"],
                dialog.result["cost"],
                dialog.result["status"],
            )
            self._refresh_jobs()

    def _edit_job(self) -> None:
        sel = self.trabajos_tree.selection()
        if not sel:
            messagebox.showinfo("Trabajos", "Seleccione un trabajo", parent=self)
            return
        job_id = int(sel[0])
        job = get_job(self.conn, job_id)
        if not job:
            return
        clients = get_clients(self.conn)
        dialog = JobDialog(self, clients, "Editar trabajo", job)
        if dialog.result:
            update_job(
                self.conn,
                job_id,
                dialog.result["description"],
                dialog.result["cost"],
                dialog.result["status"],
                dialog.result["client"].id,
            )
            self._refresh_jobs()

    def _delete_job(self) -> None:
        sel = self.trabajos_tree.selection()
        if not sel:
            messagebox.showinfo("Trabajos", "Seleccione un trabajo", parent=self)
            return
        job_id = int(sel[0])
        if messagebox.askyesno("Confirmar", "¿Eliminar trabajo seleccionado?", parent=self):
            delete_job(self.conn, job_id)
            self._refresh_jobs()

    # ------------------------------------------------------------------
    def _summary_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Resumen")

        self._stats_vars: dict[str, tk.StringVar] = {
            "clients": tk.StringVar(),
            "jobs": tk.StringVar(),
            "revenue": tk.StringVar(),
            "pending": tk.StringVar(),
        }

        labels = [
            ("Clientes:", "clients"),
            ("Trabajos:", "jobs"),
            ("Facturación total (€):", "revenue"),
            ("Pendiente (€):", "pending"),
        ]
        for i, (title, key) in enumerate(labels):
            ttk.Label(frame, text=title).grid(row=i, column=0, sticky=tk.W, padx=5, pady=5)
            ttk.Label(frame, textvariable=self._stats_vars[key]).grid(
                row=i, column=1, sticky=tk.W, padx=5, pady=5
            )

        ttk.Button(frame, text="Actualizar", command=self._refresh_stats).grid(
            row=len(labels), column=0, columnspan=2, pady=10
        )
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        stats = get_stats(self.conn)
        self._stats_vars["clients"].set(str(stats["clients"]))
        self._stats_vars["jobs"].set(str(stats["jobs"]))
        self._stats_vars["revenue"].set(f"{stats['revenue']:.2f}")
        self._stats_vars["pending"].set(f"{stats['pending']:.2f}")

    # ------------------------------------------------------------------
    def _invoice(self) -> None:
        clients = get_clients(self.conn)
        if not clients:
            messagebox.showwarning("Atención", "No hay clientes", parent=self)
            return
        listado = "\n".join(f"{i + 1}. {c.name}" for i, c in enumerate(clients))
        idx = simpledialog.askstring(
            "Factura",
            "Seleccione cliente:\n" + listado,
            parent=self,
        )
        if not idx:
            return
        try:
            cliente = clients[int(idx) - 1]
        except (ValueError, IndexError):
            messagebox.showerror("Error", "Selección inválida", parent=self)
            return
        trabajos = jobs_for_client(self.conn, cliente.id)
        if not trabajos:
            messagebox.showinfo("Factura", "No hay trabajos para este cliente", parent=self)
            return
        total = sum(t.cost for t in trabajos)
        lineas = "\n".join(f"- {t.description}: {t.cost:.2f} €" for t in trabajos)
        factura = (
            f"Factura para {cliente.name}\n{cliente.address}\n\n{lineas}\n\nTotal: {total:.2f} €"
        )
        messagebox.showinfo("Factura", factura, parent=self)
        with open(f"factura_{cliente.id}.txt", "w", encoding="utf8") as f:
            f.write(factura)
        try:
            generate_invoice_pdf(cliente, trabajos, f"factura_{cliente.id}.pdf")
        except Exception as exc:
            messagebox.showwarning("PDF", f"No se pudo generar el PDF: {exc}", parent=self)

    # ------------------------------------------------------------------
    def _on_close(self) -> None:
        self.conn.close()
        self.destroy()


def main() -> None:
    app = EmpresaApp()
    app.mainloop()


if __name__ == "__main__":
    main()
