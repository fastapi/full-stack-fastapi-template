import { createFileRoute } from "@tanstack/react-router"

import { OrdersPage } from "@/pages/orders"

export const Route = createFileRoute("/_layout/orders")({
  component: OrdersPage,
})
