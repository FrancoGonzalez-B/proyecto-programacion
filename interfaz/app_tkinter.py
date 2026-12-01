import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Any, Optional

from reportes.procesador_reportes import (
    filtrar_estadias,
    filtrar_pagos,
    resumir_recaudacion,
    transformar_estadias_a_filas,
    transformar_pagos_a_filas,
)

FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"
FORMATO_FECHA_CORTA = "%Y-%m-%d %H:%M"


def parsear_fecha_ui(texto: str, permitir_vacio: bool = False) -> Optional[datetime]:
    valor = (texto or "").strip()
    if not valor:
        if permitir_vacio:
            return None
        raise ValueError("La fecha y hora son obligatorias.")
    for fmt in (FORMATO_FECHA, FORMATO_FECHA_CORTA):
        try:
            return datetime.strptime(valor, fmt)
        except ValueError:
            continue
    raise ValueError("Formato de fecha inválido. Use YYYY-MM-DD HH:MM o YYYY-MM-DD HH:MM:SS.")


def _parsear_periodo_ui(desde: str, hasta: str) -> tuple[datetime | None, datetime | None]:
    inicio = parsear_fecha_ui(desde, permitir_vacio=True)
    fin = parsear_fecha_ui(hasta, permitir_vacio=True)
    if inicio is not None and fin is not None and inicio > fin:
        raise ValueError("La fecha Desde debe ser anterior o igual a la fecha Hasta.")
    return inicio, fin


class AplicacionEstacionamiento(tk.Tk):
    def __init__(self, servicio: Any) -> None:
        super().__init__()
        self.servicio = servicio
        self.title("Sistema de Gestión y Cobro de Estacionamiento — UCT")
        self.geometry("1120x680")
        self.minsize(980, 600)

        self._construir_ui()
        self.refrescar_todo()

    def _construir_ui(self) -> None:
        encabezado = ttk.Frame(self, padding=(12, 8))
        encabezado.pack(fill="x")
        ttk.Label(
            encabezado,
            text="Gestión y Cobro de Estacionamiento",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        ttk.Button(encabezado, text="Actualizar todas las vistas", command=self.refrescar_todo).pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.tab_operaciones = ttk.Frame(self.notebook, padding=10)
        self.tab_vehiculos = ttk.Frame(self.notebook, padding=10)
        self.tab_suscripciones = ttk.Frame(self.notebook, padding=10)
        self.tab_historial = ttk.Frame(self.notebook, padding=10)
        self.tab_reportes = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_operaciones, text="1. Ingresos y Salidas")
        self.notebook.add(self.tab_vehiculos, text="2. Vehículos")
        self.notebook.add(self.tab_suscripciones, text="3. Suscripciones Mensuales")
        self.notebook.add(self.tab_historial, text="4. Historial de Estadías y Pagos")
        self.notebook.add(self.tab_reportes, text="5. Reporte de Recaudación")

        self._construir_tab_operaciones()
        self._construir_tab_vehiculos()
        self._construir_tab_suscripciones()
        self._construir_tab_historial()
        self._construir_tab_reportes()

    def _construir_tab_operaciones(self) -> None:
        panel_forms = ttk.Frame(self.tab_operaciones)
        panel_forms.pack(fill="x", pady=(0, 10))

       
        frame_ing = ttk.LabelFrame(panel_forms, text="Registrar Ingreso", padding=10)
        frame_ing.pack(side="left", fill="both", expand=True, padx=(0, 6))

        ttk.Label(frame_ing, text="Patente:").grid(row=0, column=0, sticky="w", pady=3)
        self.ent_ing_patente = ttk.Entry(frame_ing, width=18)
        self.ent_ing_patente.grid(row=0, column=1, sticky="w", pady=3)

        ttk.Label(frame_ing, text="Modalidad:").grid(row=1, column=0, sticky="w", pady=3)
        self.cmb_ing_modalidad = ttk.Combobox(
            frame_ing, values=["minuto", "diaria"], state="readonly", width=15
        )
        self.cmb_ing_modalidad.set("minuto")
        self.cmb_ing_modalidad.grid(row=1, column=1, sticky="w", pady=3)
        ttk.Label(
            frame_ing,
            text="(Si tiene suscripción vigente, se aplica automáticamente)",
            foreground="#555",
        ).grid(row=1, column=2, sticky="w", padx=6)

        ttk.Label(frame_ing, text="Fecha/Hora Ingreso:").grid(row=2, column=0, sticky="w", pady=3)
        self.ent_ing_fecha = ttk.Entry(frame_ing, width=22)
        self.ent_ing_fecha.insert(0, datetime.now().strftime(FORMATO_FECHA))
        self.ent_ing_fecha.grid(row=2, column=1, sticky="w", pady=3)
        ttk.Button(
            frame_ing,
            text="Ahora",
            width=7,
            command=lambda: self._poner_fecha_actual(self.ent_ing_fecha),
        ).grid(row=2, column=2, sticky="w", padx=6)

        ttk.Button(frame_ing, text="Registrar Ingreso", command=self._accion_registrar_ingreso).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )

  
        frame_sal = ttk.LabelFrame(panel_forms, text="Registrar Salida y Cobro", padding=10)
        frame_sal.pack(side="left", fill="both", expand=True, padx=(6, 0))

        ttk.Label(frame_sal, text="Patente:").grid(row=0, column=0, sticky="w", pady=3)
        self.ent_sal_patente = ttk.Entry(frame_sal, width=18)
        self.ent_sal_patente.grid(row=0, column=1, sticky="w", pady=3)

        ttk.Label(frame_sal, text="Fecha/Hora Salida:").grid(row=1, column=0, sticky="w", pady=3)
        self.ent_sal_fecha = ttk.Entry(frame_sal, width=22)
        self.ent_sal_fecha.insert(0, datetime.now().strftime(FORMATO_FECHA))
        self.ent_sal_fecha.grid(row=1, column=1, sticky="w", pady=3)
        ttk.Button(
            frame_sal,
            text="Ahora",
            width=7,
            command=lambda: self._poner_fecha_actual(self.ent_sal_fecha),
        ).grid(row=1, column=2, sticky="w", padx=6)

        ttk.Button(frame_sal, text="Registrar Salida", command=self._accion_registrar_salida).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(28, 0)
        )

        frame_presentes = ttk.LabelFrame(
            self.tab_operaciones, text="Vehículos Actualmente Dentro del Estacionamiento", padding=10
        )
        frame_presentes.pack(fill="both", expand=True)

        cols = ("id", "patente", "modalidad", "ingreso")
        self.tree_presentes = ttk.Treeview(frame_presentes, columns=cols, show="headings", height=12)
        self.tree_presentes.heading("id", text="ID Estadía")
        self.tree_presentes.heading("patente", text="Patente")
        self.tree_presentes.heading("modalidad", text="Modalidad Asignada")
        self.tree_presentes.heading("ingreso", text="Fecha y Hora de Ingreso")
        self.tree_presentes.column("id", width=90, anchor="center")
        self.tree_presentes.column("patente", width=140, anchor="center")
        self.tree_presentes.column("modalidad", width=180, anchor="center")
        self.tree_presentes.column("ingreso", width=220, anchor="center")
        self.tree_presentes.pack(fill="both", expand=True)
        self.tree_presentes.bind("<<TreeviewSelect>>", self._seleccionar_presente)

    def _construir_tab_vehiculos(self) -> None:
        frame_form = ttk.LabelFrame(self.tab_vehiculos, text="Registrar Nuevo Vehículo", padding=10)
        frame_form.pack(fill="x", pady=(0, 10))

        ttk.Label(frame_form, text="Patente:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.ent_veh_patente = ttk.Entry(frame_form, width=16)
        self.ent_veh_patente.grid(row=0, column=1, sticky="w", padx=4, pady=4)

        ttk.Label(frame_form, text="Responsable:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.ent_veh_nombre = ttk.Entry(frame_form, width=25)
        self.ent_veh_nombre.grid(row=0, column=3, sticky="w", padx=4, pady=4)

        ttk.Label(frame_form, text="Teléfono:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        self.ent_veh_telefono = ttk.Entry(frame_form, width=16)
        self.ent_veh_telefono.grid(row=1, column=1, sticky="w", padx=4, pady=4)

        ttk.Label(frame_form, text="Correo:").grid(row=1, column=2, sticky="w", padx=4, pady=4)
        self.ent_veh_correo = ttk.Entry(frame_form, width=25)
        self.ent_veh_correo.grid(row=1, column=3, sticky="w", padx=4, pady=4)

        ttk.Label(frame_form, text="Ingresa al menos un teléfono o un correo.").grid(
            row=2, column=0, columnspan=4, sticky="w", padx=4, pady=4
        )

        ttk.Button(frame_form, text="Guardar Vehículo", command=self._accion_registrar_vehiculo).grid(
            row=0, column=4, rowspan=2, padx=12
        )

      
        frame_lista = ttk.LabelFrame(self.tab_vehiculos, text="Consultar Vehículos Registrados", padding=10)
        frame_lista.pack(fill="both", expand=True)

        barra_filtro = ttk.Frame(frame_lista)
        barra_filtro.pack(fill="x", pady=(0, 8))
        ttk.Label(barra_filtro, text="Buscar por patente:").pack(side="left")
        self.ent_filtro_veh = ttk.Entry(barra_filtro, width=20)
        self.ent_filtro_veh.pack(side="left", padx=6)
        ttk.Button(barra_filtro, text="Buscar", command=self._refrescar_vehiculos).pack(side="left")
        ttk.Button(
            barra_filtro,
            text="Limpiar",
            command=lambda: (self.ent_filtro_veh.delete(0, tk.END), self._refrescar_vehiculos()),
        ).pack(side="left", padx=4)

        cols = ("patente", "responsable", "telefono", "correo", "suscripcion")
        self.tree_vehiculos = ttk.Treeview(frame_lista, columns=cols, show="headings", height=12, selectmode="browse")
        for col, tit, ancho in [
            ("patente", "Patente", 110),
            ("responsable", "Responsable", 220),
            ("telefono", "Teléfono", 140),
            ("correo", "Correo", 200),
            ("suscripcion", "Estado Suscripción", 240),
        ]:
            self.tree_vehiculos.heading(col, text=tit)
            self.tree_vehiculos.column(col, width=ancho, anchor="w" if col != "patente" else "center")
        self.tree_vehiculos.pack(fill="both", expand=True)
        acciones = ttk.Frame(frame_lista)
        acciones.pack(fill="x", pady=(8, 0))
        ttk.Button(acciones, text="Editar vehículo", command=self._accion_editar_vehiculo).pack(side="left")
        ttk.Button(acciones, text="Eliminar vehículo", command=self._accion_eliminar_vehiculo).pack(side="left", padx=8)

    def _construir_tab_suscripciones(self) -> None:
        frame_susc = ttk.LabelFrame(
            self.tab_suscripciones, text="Contratar Suscripción Mensual (30 días consecutivos)", padding=12
        )
        frame_susc.pack(fill="x")

        ttk.Label(frame_susc, text="Patente del Vehículo:").grid(row=0, column=0, sticky="w", pady=5)
        self.ent_susc_patente = ttk.Entry(frame_susc, width=18)
        self.ent_susc_patente.grid(row=0, column=1, sticky="w", pady=5, padx=6)

        ttk.Label(frame_susc, text="Fecha/Hora Inicio:").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_susc_inicio = ttk.Entry(frame_susc, width=22)
        self.ent_susc_inicio.insert(0, datetime.now().strftime(FORMATO_FECHA))
        self.ent_susc_inicio.grid(row=1, column=1, sticky="w", pady=5, padx=6)
        ttk.Button(
            frame_susc,
            text="Ahora",
            width=7,
            command=lambda: self._poner_fecha_actual(self.ent_susc_inicio),
        ).grid(row=1, column=2, sticky="w")

        ttk.Button(
            frame_susc, text="Contratar y Registrar Pago Mensual", command=self._accion_contratar_suscripcion
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))

 
    def _construir_tab_historial(self) -> None:
        frame_filtros = ttk.LabelFrame(self.tab_historial, text="Filtros de Búsqueda", padding=8)
        frame_filtros.pack(fill="x", pady=(0, 8))

        ttk.Label(frame_filtros, text="Patente:").pack(side="left", padx=(0, 4))
        self.ent_hist_patente = ttk.Entry(frame_filtros, width=14)
        self.ent_hist_patente.pack(side="left", padx=(0, 10))

        ttk.Label(frame_filtros, text="Modalidad:").pack(side="left", padx=(0, 4))
        self.cmb_hist_modalidad = ttk.Combobox(
            frame_filtros, values=["Todas", "minuto", "diaria", "mensual"], state="readonly", width=11
        )
        self.cmb_hist_modalidad.set("Todas")
        self.cmb_hist_modalidad.pack(side="left", padx=(0, 10))

        ttk.Label(frame_filtros, text="Desde (YYYY-MM-DD HH:MM):").pack(side="left", padx=(0, 4))
        self.ent_hist_desde = ttk.Entry(frame_filtros, width=18)
        self.ent_hist_desde.pack(side="left", padx=(0, 10))

        ttk.Label(frame_filtros, text="Hasta (excl.):").pack(side="left", padx=(0, 4))
        self.ent_hist_hasta = ttk.Entry(frame_filtros, width=18)
        self.ent_hist_hasta.pack(side="left", padx=(0, 10))

        ttk.Button(frame_filtros, text="Aplicar Filtros", command=self._refrescar_historiales).pack(side="left", padx=4)
        ttk.Button(frame_filtros, text="Limpiar", command=self._limpiar_filtros_historial).pack(side="left")

        frame_est = ttk.LabelFrame(self.tab_historial, text="Historial de Estadías", padding=8)
        frame_est.pack(fill="both", expand=True, pady=(0, 6))

        cols_est = ("id", "patente", "modalidad", "ingreso", "salida", "duracion", "monto")
        self.tree_estadias = ttk.Treeview(frame_est, columns=cols_est, show="headings", height=7)
        for col, tit, w in [
            ("id", "ID", 55),
            ("patente", "Patente", 100),
            ("modalidad", "Modalidad", 100),
            ("ingreso", "Ingreso", 150),
            ("salida", "Salida", 150),
            ("duracion", "Duración", 140),
            ("monto", "Cobro Estadía", 110),
        ]:
            self.tree_estadias.heading(col, text=tit)
            self.tree_estadias.column(col, width=w, anchor="center")
        self.tree_estadias.pack(fill="both", expand=True)

        frame_pag = ttk.LabelFrame(self.tab_historial, text="Historial de Pagos Registrados", padding=8)
        frame_pag.pack(fill="both", expand=True)

        cols_pag = ("id", "patente", "modalidad", "origen", "fecha", "monto")
        self.tree_pagos = ttk.Treeview(frame_pag, columns=cols_pag, show="headings", height=7)
        for col, tit, w in [
            ("id", "ID Pago", 70),
            ("patente", "Patente", 100),
            ("modalidad", "Modalidad", 110),
            ("origen", "Concepto / Origen", 170),
            ("fecha", "Fecha Registro Pago", 160),
            ("monto", "Monto Pagado", 120),
        ]:
            self.tree_pagos.heading(col, text=tit)
            self.tree_pagos.column(col, width=w, anchor="center")
        self.tree_pagos.pack(fill="both", expand=True)

    def _construir_tab_reportes(self) -> None:
        frame_ctrl = ttk.LabelFrame(
            self.tab_reportes, text="Parámetros del Período (según fecha de registro del pago)", padding=10
        )
        frame_ctrl.pack(fill="x", pady=(0, 10))

        ttk.Label(frame_ctrl, text="Desde (YYYY-MM-DD HH:MM):").pack(side="left", padx=(0, 4))
        self.ent_rep_desde = ttk.Entry(frame_ctrl, width=20)
        self.ent_rep_desde.pack(side="left", padx=(0, 12))

        ttk.Label(frame_ctrl, text="Hasta (excl.):").pack(side="left", padx=(0, 4))
        self.ent_rep_hasta = ttk.Entry(frame_ctrl, width=20)
        self.ent_rep_hasta.pack(side="left", padx=(0, 12))

        ttk.Button(frame_ctrl, text="Generar Reporte", command=self._generar_reporte).pack(side="left", padx=4)
        ttk.Button(
            frame_ctrl,
            text="Todo el Histórico",
            command=lambda: (
                self.ent_rep_desde.delete(0, tk.END),
                self.ent_rep_hasta.delete(0, tk.END),
                self._generar_reporte(),
            ),
        ).pack(side="left")

       
        frame_resumen = ttk.LabelFrame(self.tab_reportes, text="Resumen Consolidado", padding=12)
        frame_resumen.pack(fill="x", pady=(0, 10))

        self.lbl_rep_total = ttk.Label(frame_resumen, text="Total Recaudado: $0", font=("Segoe UI", 12, "bold"))
        self.lbl_rep_total.grid(row=0, column=0, sticky="w", padx=10, pady=4)

        self.lbl_rep_minuto = ttk.Label(frame_resumen, text="Por Minuto: $0 (0 pagos)")
        self.lbl_rep_minuto.grid(row=1, column=0, sticky="w", padx=10, pady=3)

        self.lbl_rep_diaria = ttk.Label(frame_resumen, text="Diaria: $0 (0 pagos)")
        self.lbl_rep_diaria.grid(row=1, column=1, sticky="w", padx=25, pady=3)

        self.lbl_rep_mensual = ttk.Label(frame_resumen, text="Mensual (suscripciones únicas): $0 (0 pagos)")
        self.lbl_rep_mensual.grid(row=1, column=2, sticky="w", padx=25, pady=3)

        # Detalle de pagos considerados en el reporte
        frame_det = ttk.LabelFrame(self.tab_reportes, text="Detalle de Pagos Incluidos en el Período", padding=8)
        frame_det.pack(fill="both", expand=True)

        cols = ("id", "patente", "modalidad", "origen", "fecha", "monto")
        self.tree_reporte = ttk.Treeview(frame_det, columns=cols, show="headings", height=12)
        for col, tit, w in [
            ("id", "ID Pago", 70),
            ("patente", "Patente", 110),
            ("modalidad", "Modalidad", 110),
            ("origen", "Origen", 170),
            ("fecha", "Fecha Registro", 160),
            ("monto", "Monto", 120),
        ]:
            self.tree_reporte.heading(col, text=tit)
            self.tree_reporte.column(col, width=w, anchor="center")
        self.tree_reporte.pack(fill="both", expand=True)

  
    @staticmethod
    def _poner_fecha_actual(entry: ttk.Entry) -> None:
        entry.delete(0, tk.END)
        entry.insert(0, datetime.now().strftime(FORMATO_FECHA))

    def _seleccionar_presente(self, _event: Any) -> None:
        seleccion = self.tree_presentes.selection()
        if seleccion:
            valores = self.tree_presentes.item(seleccion[0], "values")
            if valores:
                self.ent_sal_patente.delete(0, tk.END)
                self.ent_sal_patente.insert(0, valores[1])

    def _accion_registrar_vehiculo(self) -> None:
        try:
            veh = self.servicio.registrar_vehiculo(
                self.ent_veh_patente.get(),
                self.ent_veh_nombre.get(),
                self.ent_veh_telefono.get(),
                self.ent_veh_correo.get(),
            )
            messagebox.showinfo("Vehículo registrado", f"Vehículo {veh['patente']} guardado correctamente.")
            self.ent_veh_patente.delete(0, tk.END)
            self.ent_veh_nombre.delete(0, tk.END)
            self.ent_veh_telefono.delete(0, tk.END)
            self.ent_veh_correo.delete(0, tk.END)
            self.refrescar_todo()
        except Exception as exc:
            messagebox.showerror("Error al registrar vehículo", str(exc))

    def _vehiculo_seleccionado(self) -> tuple | None:
        seleccion = self.tree_vehiculos.selection()
        if not seleccion:
            messagebox.showwarning("Seleccione un vehículo", "Seleccione un registro de la tabla.", parent=self)
            return None
        return tuple(self.tree_vehiculos.item(seleccion[0], "values"))

    def _accion_editar_vehiculo(self) -> None:
        valores = self._vehiculo_seleccionado()
        if valores is None:
            return
        patente_original = str(valores[0])
        ventana = tk.Toplevel(self)
        ventana.title(f"Editar vehículo {patente_original}")
        ventana.transient(self)
        ventana.resizable(False, False)
        formulario = ttk.Frame(ventana, padding=16)
        formulario.pack(fill="both", expand=True)
        campos = []
        for fila, (etiqueta, valor) in enumerate(zip(
            ("Patente", "Responsable", "Teléfono", "Correo"), valores[:4]
        )):
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=5)
            entrada = ttk.Entry(formulario, width=32)
            entrada.insert(0, str(valor))
            entrada.grid(row=fila, column=1, padx=8, pady=5)
            campos.append(entrada)
        ttk.Label(
            formulario,
            text="Si existe historial, solo se permite modificar responsable y contacto.",
            wraplength=350,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=8)

        def guardar() -> None:
            try:
                vehiculo = self.servicio.actualizar_vehiculo(
                    patente_original, *(campo.get() for campo in campos)
                )
            except Exception as exc:
                messagebox.showerror("Error al editar vehículo", str(exc), parent=ventana)
                return
            ventana.destroy()
            self.ent_filtro_veh.delete(0, tk.END)
            self.refrescar_todo()
            messagebox.showinfo("Vehículo actualizado", f"Vehículo {vehiculo['patente']} actualizado correctamente.", parent=self)

        botones = ttk.Frame(formulario)
        botones.grid(row=5, column=0, columnspan=2, sticky="e")
        ttk.Button(botones, text="Cancelar", command=ventana.destroy).pack(side="left", padx=5)
        ttk.Button(botones, text="Guardar cambios", command=guardar).pack(side="left")
        ventana.bind("<Escape>", lambda _event: ventana.destroy())
        ventana.grab_set()
        campos[0].focus_set()

    def _accion_eliminar_vehiculo(self) -> None:
        valores = self._vehiculo_seleccionado()
        if valores is None:
            return
        patente = str(valores[0])
        if not messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Eliminar el vehículo {patente}? Esta acción no se puede deshacer.",
            parent=self,
        ):
            return
        try:
            self.servicio.eliminar_vehiculo(patente)
        except Exception as exc:
            messagebox.showerror("Error al eliminar vehículo", str(exc), parent=self)
            return
        self.refrescar_todo()
        messagebox.showinfo("Vehículo eliminado", f"Vehículo {patente} eliminado correctamente.", parent=self)

    def _accion_registrar_ingreso(self) -> None:
        try:
            fecha_ing = parsear_fecha_ui(self.ent_ing_fecha.get())
            est = self.servicio.registrar_ingreso(
                self.ent_ing_patente.get(),
                self.cmb_ing_modalidad.get(),
                fecha_ing,
            )
            messagebox.showinfo(
                "Ingreso registrado",
                f"Ingreso registrado para {est['patente']} bajo modalidad '{est['modalidad']}'.",
            )
            self.ent_ing_patente.delete(0, tk.END)
            self.refrescar_todo()
        except Exception as exc:
            messagebox.showerror("Error al registrar ingreso", str(exc))

    def _accion_registrar_salida(self) -> None:
        try:
            fecha_sal = parsear_fecha_ui(self.ent_sal_fecha.get())
            est = self.servicio.registrar_salida(self.ent_sal_patente.get(), fecha_sal)
            monto_fmt = f"${int(est['monto_cobrado']):,}".replace(",", ".")
            messagebox.showinfo(
                "Salida registrada",
                f"Salida de {est['patente']} finalizada.\n"
                f"Modalidad: {est['modalidad']}\n"
                f"Duración: {est['duracion_texto']}\n"
                f"Monto cobrado: {monto_fmt}",
            )
            self.ent_sal_patente.delete(0, tk.END)
            self.refrescar_todo()
        except Exception as exc:
            messagebox.showerror("Error al registrar salida", str(exc))

    def _accion_contratar_suscripcion(self) -> None:
        try:
            fecha_ini = parsear_fecha_ui(self.ent_susc_inicio.get())
            susc = self.servicio.contratar_suscripcion(self.ent_susc_patente.get(), fecha_ini)
            messagebox.showinfo(
                "Suscripción contratada",
                f"Suscripción registrada para {susc['patente']}.\n"
                f"Vigencia: {susc['fecha_inicio'].strftime(FORMATO_FECHA_CORTA)} "
                f"hasta {susc['fecha_fin'].strftime(FORMATO_FECHA_CORTA)}.",
            )
            self.ent_susc_patente.delete(0, tk.END)
            self.refrescar_todo()
        except Exception as exc:
            messagebox.showerror("Error al contratar suscripción", str(exc))

    def _limpiar_filtros_historial(self) -> None:
        self.ent_hist_patente.delete(0, tk.END)
        self.cmb_hist_modalidad.set("Todas")
        self.ent_hist_desde.delete(0, tk.END)
        self.ent_hist_hasta.delete(0, tk.END)
        self._refrescar_historiales()

    def _refrescar_presentes(self) -> None:
        for item in self.tree_presentes.get_children():
            self.tree_presentes.delete(item)
        for est in self.servicio.obtener_vehiculos_presentes():
            self.tree_presentes.insert(
                "",
                tk.END,
                values=(
                    est["id_estadia"],
                    est["patente"],
                    est["modalidad"].capitalize(),
                    est["fecha_ingreso"].strftime(FORMATO_FECHA),
                ),
            )

    def _refrescar_vehiculos(self) -> None:
        for item in self.tree_vehiculos.get_children():
            self.tree_vehiculos.delete(item)
        for v in self.servicio.consultar_vehiculos(self.ent_filtro_veh.get()):
            self.tree_vehiculos.insert(
                "",
                tk.END,
                values=(
                    v["patente"],
                    v["nombre_responsable"],
                    v["telefono"],
                    v.get("correo", ""),
                    v.get("suscripcion_activa", ""),
                ),
            )

    def _refrescar_historiales(self) -> None:
        try:
            desde, hasta = _parsear_periodo_ui(self.ent_hist_desde.get(), self.ent_hist_hasta.get())
            patente = self.ent_hist_patente.get()
            modalidad = self.cmb_hist_modalidad.get()

            estadias_filtradas = filtrar_estadias(
                self.servicio.obtener_historial_estadias(),
                fecha_inicio=desde,
                fecha_fin=hasta,
                modalidad=modalidad,
                patente=patente,
            )
            pagos_filtrados = filtrar_pagos(
                self.servicio.obtener_pagos(),
                fecha_inicio=desde,
                fecha_fin=hasta,
                modalidad=modalidad,
                patente=patente,
            )

            for item in self.tree_estadias.get_children():
                self.tree_estadias.delete(item)
            for fila in transformar_estadias_a_filas(estadias_filtradas):
                self.tree_estadias.insert("", tk.END, values=fila)

            for item in self.tree_pagos.get_children():
                self.tree_pagos.delete(item)
            for fila in transformar_pagos_a_filas(pagos_filtrados):
                self.tree_pagos.insert("", tk.END, values=fila)
        except Exception as exc:
            messagebox.showerror("Error en filtros de historial", str(exc))

    def _generar_reporte(self) -> None:
        try:
            desde, hasta = _parsear_periodo_ui(self.ent_rep_desde.get(), self.ent_rep_hasta.get())

            resumen = resumir_recaudacion(self.servicio.obtener_pagos(), fecha_inicio=desde, fecha_fin=hasta)
            fmt = lambda n: f"${int(n):,}".replace(",", ".")

            self.lbl_rep_total.config(
                text=f"Total Recaudado: {fmt(resumen['total_general'])} ({resumen['cantidad_pagos']} pagos)"
            )
            m = resumen["por_modalidad"]["minuto"]
            d = resumen["por_modalidad"]["diaria"]
            s = resumen["por_modalidad"]["mensual"]

            self.lbl_rep_minuto.config(text=f"Por Minuto: {fmt(m['monto'])} ({m['cantidad']} pagos)")
            self.lbl_rep_diaria.config(text=f"Diaria: {fmt(d['monto'])} ({d['cantidad']} pagos)")
            self.lbl_rep_mensual.config(
                text=f"Mensual (suscripciones únicas): {fmt(s['monto'])} ({s['cantidad']} pagos)"
            )

            for item in self.tree_reporte.get_children():
                self.tree_reporte.delete(item)
            for fila in transformar_pagos_a_filas(resumen["pagos_filtrados"]):
                self.tree_reporte.insert("", tk.END, values=fila)
        except Exception as exc:
            messagebox.showerror("Error al generar reporte", str(exc))

    def refrescar_todo(self) -> None:
        self._refrescar_presentes()
        self._refrescar_vehiculos()
        self._refrescar_historiales()
        self._generar_reporte()
