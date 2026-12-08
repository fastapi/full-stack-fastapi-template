import { Cup, Plus } from "@gravity-ui/icons"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useMemo, useState } from "react"

import { api, money, patchBody } from "@/api"
import {
  DataTableCard as MasterTable,
  SettingsField as FormRow,
  SettingsSection as FormSection,
  SettingsSectionForm as SettingsShell,
  StatusPill,
} from "@/components/ui-kit"
import { Button, Input, Select, SelectItem, Switch, Textarea } from "@/ui/controls"

type Category = {
  id: string
  name: string
  description: string
  display_order: number
  is_active: boolean
}

type VariantOption = {
  name: string
  price_delta: string
  is_available: boolean
  display_order: number
}

type VariantGroup = {
  name: string
  min_selections: number
  max_selections: number
  display_order: number
  options: VariantOption[]
}

type MenuItem = {
  id: string
  menu_category_id: string
  category_name: string
  name: string
  description: string
  photo_url: string | null
  base_price: string
  prep_time_minutes: number
  is_available: boolean
  is_featured: boolean
  display_order: number
  variant_groups: VariantGroup[]
}

const emptyItem = {
  menu_category_id: "",
  name: "",
  description: "",
  photo_url: "",
  base_price: "0",
  prep_time_minutes: 15,
  is_available: true,
  is_featured: false,
  display_order: 0,
  variant_groups: [] as VariantGroup[],
}

export function MenuCatalogPage() {
  const client = useQueryClient()
  const categories = useQuery({
    queryKey: ["restaurant-menu-categories"],
    queryFn: () => api<Category[]>("/restaurant-menu/categories"),
  })
  const items = useQuery({
    queryKey: ["restaurant-menu-items"],
    queryFn: () => api<MenuItem[]>("/restaurant-menu/items"),
  })
  const [categoryFilter, setCategoryFilter] = useState("all")
  const [editing, setEditing] = useState(false)
  const [form, setForm] = useState(emptyItem)
  const [categoryName, setCategoryName] = useState("")

  const rows = useMemo(() => {
    const all = items.data ?? []
    if (categoryFilter === "all") return all
    return all.filter((row) => row.menu_category_id === categoryFilter)
  }, [items.data, categoryFilter])

  const saveCategory = useMutation({
    mutationFn: () =>
      api("/restaurant-menu/categories", {
        method: "POST",
        body: JSON.stringify({
          name: categoryName,
          description: "",
          display_order: 0,
          is_active: true,
        }),
      }),
    onSuccess: async () => {
      setCategoryName("")
      await client.invalidateQueries({ queryKey: ["restaurant-menu-categories"] })
    },
  })

  const saveItem = useMutation({
    mutationFn: () =>
      api("/restaurant-menu/items", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          base_price: Number(form.base_price || 0),
          photo_url: form.photo_url || null,
          variant_groups: form.variant_groups.map((group) => ({
            name: group.name,
            min_selections: group.min_selections,
            max_selections: group.max_selections,
            display_order: group.display_order,
            options: group.options.map((option) => ({
              name: option.name,
              price_delta: Number(option.price_delta || 0),
              is_available: option.is_available,
              display_order: option.display_order,
            })),
          })),
        }),
      }),
    onSuccess: async () => {
      setEditing(false)
      setForm(emptyItem)
      await client.invalidateQueries({ queryKey: ["restaurant-menu-items"] })
    },
  })

  if (editing) {
    return (
      <SettingsShell
        title="Nuevo platillo"
        description="Define precio, foto y grupos de variantes para la carta digital."
        icon={<Cup width={22} height={22} />}
        onReset={() => {
          setEditing(false)
          setForm(emptyItem)
        }}
        action={
          <Button
            className="rounded-full bg-accent text-accent-foreground font-semibold"
            onPress={() => saveItem.mutate()}
          >
            Guardar platillo
          </Button>
        }
      >
        <FormSection title="Platillo" description="Datos principales visibles en la micro-landing.">
          <FormRow label="Categoría de carta">
            <Select
              selectedKeys={form.menu_category_id ? [form.menu_category_id] : []}
              onChange={(event) =>
                setForm((current) => ({ ...current, menu_category_id: event.target.value }))
              }
            >
              {(categories.data ?? []).map((category) => (
                <SelectItem key={category.id} id={category.id}>
                  {category.name}
                </SelectItem>
              ))}
            </Select>
          </FormRow>
          <FormRow label="Nombre">
            <Input
              hideLabel
              label="Nombre"
              value={form.name}
              onValueChange={(value) => setForm((current) => ({ ...current, name: value }))}
            />
          </FormRow>
          <FormRow label="Descripción">
            <Textarea
              value={form.description}
              onValueChange={(value) => setForm((current) => ({ ...current, description: value }))}
            />
          </FormRow>
          <FormRow label="Precio base">
            <Input
              hideLabel
              label="Precio"
              value={form.base_price}
              onValueChange={(value) => setForm((current) => ({ ...current, base_price: value }))}
            />
          </FormRow>
          <FormRow label="URL de foto">
            <Input
              hideLabel
              label="Foto"
              value={form.photo_url}
              onValueChange={(value) => setForm((current) => ({ ...current, photo_url: value }))}
              placeholder="/uploads/menu/..."
            />
          </FormRow>
        </FormSection>
        <FormSection title="Variantes" description="Grupos obligatorios u opcionales con ajuste de precio.">
          {form.variant_groups.map((group, groupIndex) => (
            <div key={groupIndex} className="space-y-3 rounded-2xl border border-zinc-800 p-4">
              <FormRow label="Nombre del grupo">
                <Input
                  hideLabel
                  label="Grupo"
                  value={group.name}
                  onValueChange={(value) =>
                    setForm((current) => {
                      const next = [...current.variant_groups]
                      next[groupIndex] = { ...next[groupIndex], name: value }
                      return { ...current, variant_groups: next }
                    })
                  }
                />
              </FormRow>
              <FormRow label="Mín / Máx">
                <div className="flex gap-2">
                  <Input
                    hideLabel
                    label="Mín"
                    value={String(group.min_selections)}
                    onValueChange={(value) =>
                      setForm((current) => {
                        const next = [...current.variant_groups]
                        next[groupIndex] = {
                          ...next[groupIndex],
                          min_selections: Number(value || 0),
                        }
                        return { ...current, variant_groups: next }
                      })
                    }
                  />
                  <Input
                    hideLabel
                    label="Máx"
                    value={String(group.max_selections)}
                    onValueChange={(value) =>
                      setForm((current) => {
                        const next = [...current.variant_groups]
                        next[groupIndex] = {
                          ...next[groupIndex],
                          max_selections: Number(value || 1),
                        }
                        return { ...current, variant_groups: next }
                      })
                    }
                  />
                </div>
              </FormRow>
              {group.options.map((option, optionIndex) => (
                <div key={optionIndex} className="grid gap-2 sm:grid-cols-2">
                  <Input
                    hideLabel
                    label="Opción"
                    value={option.name}
                    placeholder="Opción"
                    onValueChange={(value) =>
                      setForm((current) => {
                        const next = [...current.variant_groups]
                        const options = [...next[groupIndex].options]
                        options[optionIndex] = { ...options[optionIndex], name: value }
                        next[groupIndex] = { ...next[groupIndex], options }
                        return { ...current, variant_groups: next }
                      })
                    }
                  />
                  <Input
                    hideLabel
                    label="Delta"
                    value={option.price_delta}
                    placeholder="+$"
                    onValueChange={(value) =>
                      setForm((current) => {
                        const next = [...current.variant_groups]
                        const options = [...next[groupIndex].options]
                        options[optionIndex] = { ...options[optionIndex], price_delta: value }
                        next[groupIndex] = { ...next[groupIndex], options }
                        return { ...current, variant_groups: next }
                      })
                    }
                  />
                </div>
              ))}
              <Button
                variant="bordered"
                onPress={() =>
                  setForm((current) => {
                    const next = [...current.variant_groups]
                    next[groupIndex] = {
                      ...next[groupIndex],
                      options: [
                        ...next[groupIndex].options,
                        { name: "", price_delta: "0", is_available: true, display_order: 0 },
                      ],
                    }
                    return { ...current, variant_groups: next }
                  })
                }
              >
                + Opción
              </Button>
            </div>
          ))}
          <div className="flex flex-wrap gap-2 pt-4">
            <Button
              variant="bordered"
              onPress={() =>
                setForm((current) => ({
                  ...current,
                  variant_groups: [
                    ...current.variant_groups,
                    {
                      name: "",
                      min_selections: 1,
                      max_selections: 1,
                      display_order: 0,
                      options: [{ name: "", price_delta: "0", is_available: true, display_order: 0 }],
                    },
                  ],
                }))
              }
            >
              + Grupo de variantes
            </Button>
            <Button
              className="rounded-full bg-accent text-accent-foreground font-semibold"
              onPress={() => saveItem.mutate()}
              isLoading={saveItem.isPending}
            >
              Guardar platillo
            </Button>
          </div>
        </FormSection>
      </SettingsShell>
    )
  }

  return (
    <div className="mx-auto w-[70%] space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-2xl border border-zinc-800/80 bg-background-secondary p-6">
        <h2 className="text-4xl font-semibold text-white">Categorías de carta</h2>
        <p className="mt-1 text-sm text-zinc-400">Entradas, bebidas, postres…</p>
        <div className="mt-4 flex flex-wrap gap-2">
          {(categories.data ?? []).map((category) => (
            <span key={category.id} className="rounded-full border border-zinc-700 px-3 py-1 text-sm text-zinc-200">
              {category.name}
            </span>
          ))}
        </div>
        <div className="mt-4 flex gap-2">
          <Input
            className="max-w-sm"
            hideLabel
            label="Nueva categoría"
            value={categoryName}
            onValueChange={setCategoryName}
            placeholder="Nueva categoría"
          />
          <Button
            className="rounded-full bg-accent text-accent-foreground font-semibold"
            onPress={() => categoryName.trim() && saveCategory.mutate()}
          >
            Agregar
          </Button>
        </div>
      </div>

      <MasterTable
        crumbs={["Dashboard", "Menú y Carta"]}
        title="Carta y variantes"
        description="Administra platillos, disponibilidad y modificadores."
        rows={rows}
        searchText={(row) => `${row.name} ${row.category_name} ${row.description}`}
        extra={
          <div className="flex items-center gap-2">
            <Select
              selectedKeys={[categoryFilter]}
              onChange={(event) => setCategoryFilter(event.target.value || "all")}
              ariaLabel="Filtrar categoría"
              className="w-56"
            >
              <SelectItem id="all">Todas las categorías</SelectItem>
              {(categories.data ?? []).map((category) => (
                <SelectItem key={category.id} id={category.id}>
                  {category.name}
                </SelectItem>
              ))}
            </Select>
            <Button
              className="rounded-full bg-accent text-accent-foreground font-semibold"
              onPress={() => {
                setForm({
                  ...emptyItem,
                  menu_category_id: categories.data?.[0]?.id ?? "",
                })
                setEditing(true)
              }}
            >
              <Plus width={16} height={16} /> Nuevo platillo
            </Button>
          </div>
        }
        columns={[
          {
            key: "name",
            label: "Platillo",
            render: (row) => (
              <div>
                <p className="text-base font-semibold text-white">{row.name}</p>
                <p className="text-sm text-zinc-400">{row.category_name}</p>
              </div>
            ),
          },
          {
            key: "price",
            label: "Precio",
            render: (row) => <span className="tabular-nums">{money(row.base_price)}</span>,
          },
          {
            key: "variants",
            label: "Variantes",
            render: (row) => (
              <span className="text-sm text-zinc-300">{row.variant_groups?.length ?? 0} grupos</span>
            ),
          },
          {
            key: "available",
            label: "Disponible",
            render: (row) => (
              <div className="flex items-center gap-2">
                <Switch
                  size="sm"
                  isSelected={row.is_available}
                  onValueChange={(value) => {
                    void api(
                      `/restaurant-menu/items/${row.id}/availability`,
                      patchBody({ is_available: value }),
                    ).then(() => client.invalidateQueries({ queryKey: ["restaurant-menu-items"] }))
                  }}
                />
                <StatusPill color={row.is_available ? "success" : "warning"}>
                  {row.is_available ? "Disponible" : "Agotado"}
                </StatusPill>
              </div>
            ),
          },
        ]}
      />
    </div>
  )
}
