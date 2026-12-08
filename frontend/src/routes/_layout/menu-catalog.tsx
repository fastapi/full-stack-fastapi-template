import { createFileRoute } from "@tanstack/react-router"

import { MenuCatalogPage } from "@/pages/menu-catalog"

export const Route = createFileRoute("/_layout/menu-catalog")({
  component: MenuCatalogPage,
})
