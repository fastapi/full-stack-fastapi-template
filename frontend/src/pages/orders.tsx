import { Boxes3, Printer } from "@gravity-ui/icons"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useMemo, useRef, useState } from "react"
import { toast } from "@heroui/react"

import { api, money, patchBody } from "@/api"
import { StatusPill } from "@/components/ui-kit"
import { Button } from "@/ui/controls"

type Order = {
  id: string
  order_number: string
  customer_name: string
  customer_phone: string
  fulfillment_type: string
  delivery_address: string
  items_json: Array<{
    name: string
    quantity: number
    notes?: string
    unit_price?: string
    variants?: Array<{ group_name: string; option_name: string }>
  }>
  subtotal: string
  delivery_fee: string
  tax_amount: string
  total_amount: string
  payment_method: string
  status: string
  customer_notes?: string | null
  created_at: string
}

type Counts = {
  new: number
  preparing: number
  ready: number
  out_for_delivery: number
  active: number
}

const FILTERS: Array<{ key: string; label: string }> = [
  { key: "new", label: "Nuevos" },
  { key: "preparing", label: "En cocina" },
  { key: "ready", label: "Listos / En camino" },
  { key: "delivered", label: "Entregados" },
  { key: "cancelled", label: "Cancelados" },
]

const NEXT: Record<string, string | null> = {
  new: "accepted",
  accepted: "preparing",
  preparing: "ready",
  ready: "out_for_delivery",
  out_for_delivery: "delivered",
  delivered: null,
  cancelled: null,
}

const LABEL: Record<string, string> = {
  new: "Nuevo",
  accepted: "Aceptado",
  preparing: "En cocina",
  ready: "Listo",
  out_for_delivery: "En camino",
  delivered: "Entregado",
  cancelled: "Cancelado",
}

export function OrdersPage() {
  const client = useQueryClient()
  const [filter, setFilter] = useState("new")
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const seen = useRef<Set<string>>(new Set())

  const counts = useQuery({
    queryKey: ["restaurant-order-counts"],
    queryFn: () => api<Counts>("/restaurant-orders/counts"),
    refetchInterval: 10_000,
  })

  const orders = useQuery({
    queryKey: ["restaurant-orders", filter],
    queryFn: () => {
      const status =
        filter === "ready"
          ? undefined
          : filter
      return api<Order[]>(`/restaurant-orders${status ? `?status=${status}` : ""}`)
    },
    refetchInterval: 8_000,
  })

  const rows = useMemo(() => {
    const all = orders.data ?? []
    if (filter === "ready") {
      return all.filter((row) => row.status === "ready" || row.status === "out_for_delivery")
    }
    if (filter === "preparing") {
      return all.filter((row) => row.status === "accepted" || row.status === "preparing")
    }
    return all
  }, [orders.data, filter])

  const selected = rows.find((row) => row.id === selectedId) ?? rows[0] ?? null

  useEffect(() => {
    const list = orders.data ?? []
    for (const row of list) {
      if (row.status !== "new") continue
      if (seen.current.has(row.id)) continue
      seen.current.add(row.id)
      toast.success("Nuevo pedido recibido", {
        description: `${row.customer_name} · ${row.order_number}`,
        timeout: 6000,
      })
      try {
        const audio = new Audio(
          "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=",
        )
        void audio.play().catch(() => undefined)
      } catch {
        // ignore
      }
    }
  }, [orders.data])

  const advance = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      api(`/restaurant-orders/${id}/status`, patchBody({ status })),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["restaurant-orders"] })
      await client.invalidateQueries({ queryKey: ["restaurant-order-counts"] })
    },
  })

  function printTicket(order: Order) {
    const win = window.open("", "_blank", "noopener,noreferrer,width=420,height=720")
    if (!win) return
    const lines = order.items_json
      .map((item) => {
        const variants = (item.variants ?? [])
          .map((variant) => `  - ${variant.group_name}: ${variant.option_name}`)
          .join("<br/>")
        return `<div><strong>${item.quantity}× ${item.name}</strong>${variants ? `<br/>${variants}` : ""}${
          item.notes ? `<br/><em>${item.notes}</em>` : ""
        }</div>`
      })
      .join("<hr/>")
    win.document.write(`<!doctype html><html><head><title>${order.order_number}</title>
      <style>
        body{font-family:ui-monospace,Menlo,monospace;padding:16px;color:#111}
        h1{font-size:18px;margin:0 0 8px}
        .muted{color:#555;font-size:12px}
        hr{border:none;border-top:1px dashed #999;margin:8px 0}
      </style></head><body>
      <h1>${order.order_number}</h1>
      <div class="muted">${order.customer_name} · ${order.customer_phone}</div>
      <div class="muted">${order.fulfillment_type === "delivery" ? `Domicilio: ${order.delivery_address}` : "Recoger en sucursal"}</div>
      <hr/>${lines}<hr/>
      <div>Total: ${money(order.total_amount)}</div>
      <div class="muted">${order.customer_notes || ""}</div>
      <script>window.print()</script></body></html>`)
    win.document.close()
  }

  return (
    <div className="mx-auto w-[70%] space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-5xl font-bold leading-none text-white">Pedidos en vivo</h1>
          <p className="mt-1 text-base text-zinc-400">
            Comanda de cocina · {counts.data?.active ?? 0} activos
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {FILTERS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`rounded-full border px-4 py-2 text-sm font-semibold ${
                filter === item.key
                  ? "border-accent bg-accent text-accent-foreground"
                  : "border-zinc-700 text-zinc-300"
              }`}
              onClick={() => setFilter(item.key)}
            >
              {item.label}
              {item.key === "new" && counts.data?.new ? ` (${counts.data.new})` : ""}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_24rem]">
        <div className="space-y-3">
          {rows.map((row) => (
            <button
              key={row.id}
              type="button"
              onClick={() => setSelectedId(row.id)}
              className={`w-full rounded-2xl border p-4 text-left ${
                selected?.id === row.id ? "border-accent bg-background-secondary" : "border-zinc-800 bg-background-secondary"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-base font-semibold text-white">{row.order_number}</p>
                  <p className="text-sm text-zinc-400">
                    {row.customer_name} · {row.fulfillment_type === "delivery" ? "Domicilio" : "Recoger"}
                  </p>
                </div>
                <StatusPill color={row.status === "new" ? "warning" : "success"}>
                  {LABEL[row.status] ?? row.status}
                </StatusPill>
              </div>
              <p className="mt-2 text-sm text-zinc-300">
                {row.items_json.map((item) => `${item.quantity}× ${item.name}`).join(", ")}
              </p>
              <p className="mt-2 text-sm font-semibold tabular-nums text-accent">{money(row.total_amount)}</p>
            </button>
          ))}
          {!rows.length ? (
            <div className="rounded-2xl border border-zinc-800 bg-background-secondary p-8 text-center text-zinc-400">
              <Boxes3 className="mx-auto mb-3" width={28} height={28} />
              No hay pedidos en este filtro.
            </div>
          ) : null}
        </div>

        <aside className="rounded-2xl border border-zinc-800 bg-background-secondary p-6 lg:sticky lg:top-6">
          {selected ? (
            <div className="space-y-4">
              <div>
                <h2 className="text-2xl font-semibold text-white">{selected.order_number}</h2>
                <p className="text-sm text-zinc-400">
                  {selected.customer_name} · {selected.customer_phone}
                </p>
              </div>
              <div className="space-y-3">
                {selected.items_json.map((item, index) => (
                  <div key={`${item.name}-${index}`} className="rounded-xl border border-zinc-800 p-3">
                    <p className="font-semibold text-white">
                      {item.quantity}× {item.name}
                    </p>
                    {(item.variants ?? []).map((variant) => (
                      <p key={`${variant.group_name}-${variant.option_name}`} className="text-xs text-zinc-400">
                        {variant.group_name}: {variant.option_name}
                      </p>
                    ))}
                    {item.notes ? <p className="text-xs text-zinc-500">Nota: {item.notes}</p> : null}
                  </div>
                ))}
              </div>
              {selected.customer_notes ? (
                <p className="rounded-xl border border-zinc-800 bg-background-tertiary p-3 text-sm text-zinc-300">
                  Cocina: {selected.customer_notes}
                </p>
              ) : null}
              <div className="flex justify-between text-sm">
                <span className="text-zinc-400">Total</span>
                <span className="font-semibold tabular-nums text-accent">{money(selected.total_amount)}</span>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button variant="bordered" className="rounded-full" onPress={() => printTicket(selected)}>
                  <Printer width={16} height={16} /> Imprimir ticket
                </Button>
                {NEXT[selected.status] ? (
                  <Button
                    className="rounded-full bg-accent text-accent-foreground font-semibold"
                    onPress={() =>
                      advance.mutate({ id: selected.id, status: NEXT[selected.status] as string })
                    }
                  >
                    Marcar {LABEL[NEXT[selected.status] as string]}
                  </Button>
                ) : null}
                {selected.status !== "cancelled" && selected.status !== "delivered" ? (
                  <Button
                    variant="bordered"
                    className="rounded-full"
                    onPress={() => advance.mutate({ id: selected.id, status: "cancelled" })}
                  >
                    Cancelar
                  </Button>
                ) : null}
              </div>
            </div>
          ) : (
            <p className="text-sm text-zinc-400">Selecciona un pedido para ver el detalle.</p>
          )}
        </aside>
      </div>
    </div>
  )
}
