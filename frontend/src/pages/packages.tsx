import { Box as PackageIcon } from "@gravity-ui/icons"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useNavigate } from "@tanstack/react-router"
import { useState } from "react"

import { api, money, patchBody } from "@/api"
import { GalleryManager, type GalleryItem } from "@/components/GalleryManager"
import { RowActions } from "@/components/master/RowActions"
import { DataTableCard as MasterTable, SettingsActions as FormActions, SettingsField as FormRow, SettingsSection as FormSection, SettingsSectionForm as SettingsShell, StatusPill } from "@/components/ui-kit"
import { Avatar, Chip, Input, Select, SelectItem, Switch, Textarea } from "@/ui/controls"

type Group = {
  id: string
  group_name: string
  min_choices: number
  max_choices: number
  options: { id: string; recipe_id: string; recipe_name: string }[]
}
type RecipeOption = { id: string; name: string }

function VariantGroupCard({
  group,
  recipes,
  optionRecipe,
  onOptionRecipe,
  onChanged,
  onError,
}: {
  group: Group
  recipes: RecipeOption[]
  optionRecipe: string
  onOptionRecipe: (value: string) => void
  onChanged: () => Promise<unknown>
  onError: (message: string) => void
}) {
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(group.group_name)
  const [minChoices, setMinChoices] = useState(String(group.min_choices))
  const [maxChoices, setMaxChoices] = useState(String(group.max_choices))
  const [saving, setSaving] = useState(false)

  function beginEdit() {
    setName(group.group_name)
    setMinChoices(String(group.min_choices))
    setMaxChoices(String(group.max_choices))
    setEditing(true)
  }

  async function saveGroup() {
    setSaving(true)
    onError("")
    try {
      await api(
        `/menu/groups/${group.id}`,
        patchBody({
          group_name: name,
          min_choices: Number(minChoices),
          max_choices: Number(maxChoices),
        }),
      )
      setEditing(false)
      await onChanged()
    } catch (reason) {
      onError(reason instanceof Error ? reason.message : "No se pudo guardar el grupo")
    } finally {
      setSaving(false)
    }
  }

  async function removeGroup() {
    setSaving(true)
    onError("")
    try {
      for (const option of group.options) {
        await api(`/menu/options/${option.id}`, { method: "DELETE" })
      }
      await api(`/menu/groups/${group.id}`, { method: "DELETE" })
      await onChanged()
    } catch (reason) {
      onError(reason instanceof Error ? reason.message : "No se pudo quitar el grupo")
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-3 rounded-xl bg-zinc-800/40 p-4">
      {editing ? (
        <div className="space-y-3">
          <Input hideLabel label="Nombre del grupo" value={name} onValueChange={setName} />
          <div className="grid gap-3 sm:grid-cols-2">
            <Input hideLabel label="Mínimo" type="number" value={minChoices} onValueChange={setMinChoices} />
            <Input hideLabel label="Máximo" type="number" value={maxChoices} onValueChange={setMaxChoices} />
          </div>
          <div className="flex gap-3">
            <button
              type="button"
              className="rounded-full bg-accent px-5 py-2 text-sm font-semibold text-accent-foreground disabled:opacity-60"
              disabled={saving}
              onClick={() => void saveGroup()}
            >
              Guardar grupo
            </button>
            <button type="button" className="text-sm text-zinc-300" onClick={() => setEditing(false)}>
              Cancelar
            </button>
          </div>
        </div>
      ) : (
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-base font-semibold text-white">{group.group_name}</p>
            <p className="text-sm text-zinc-400">
              Mínimo {group.min_choices} · máximo {group.max_choices}
            </p>
          </div>
          <div className="flex shrink-0 gap-3">
            <button type="button" className="text-sm font-medium text-accent" onClick={beginEdit}>
              Editar
            </button>
            <button
              type="button"
              className="text-sm text-rose-400 disabled:opacity-60"
              disabled={saving}
              onClick={() => void removeGroup()}
            >
              Quitar
            </button>
          </div>
        </div>
      )}
      <ul className="space-y-1">
        {group.options.map((option) => (
          <li key={option.id} className="flex items-center justify-between text-base text-zinc-200">
            <span>{option.recipe_name}</span>
            <button
              type="button"
              className="text-sm text-rose-400"
              onClick={() => {
                void api(`/menu/options/${option.id}`, { method: "DELETE" })
                  .then(() => onChanged())
                  .catch((reason: unknown) =>
                    onError(reason instanceof Error ? reason.message : "No se pudo quitar la opción"),
                  )
              }}
            >
              Quitar
            </button>
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap items-center gap-3">
        <Select
          hideLabel
          label="Receta de la opción"
          className="min-w-56"
          selectedKeys={optionRecipe ? [optionRecipe] : []}
          onChange={(event) => onOptionRecipe(event.target.value)}
        >
          {recipes.map((recipe) => (
            <SelectItem id={recipe.id} key={recipe.id}>
              {recipe.name}
            </SelectItem>
          ))}
        </Select>
        <button
          type="button"
          className="rounded-full border border-zinc-700 px-4 py-2 text-sm text-white"
          onClick={() => {
            if (!optionRecipe) return
            void api(`/menu/groups/${group.id}/options`, {
              method: "POST",
              body: JSON.stringify({ recipe_id: optionRecipe }),
            })
              .then(() => onChanged())
              .catch((reason: unknown) =>
                onError(reason instanceof Error ? reason.message : "No se pudo agregar la opción"),
              )
          }}
        >
          Agregar opción
        </button>
      </div>
    </div>
  )
}
type Package = {
  id: string
  category_id: string
  category_name: string
  name: string
  description: string
  photo_url: string | null
  gallery_images?: string[]
  pricing_type: "PER_GUEST" | "PER_EVENT" | "PER_HOUR" | "PER_UNIT"
  base_price_per_guest: string
  min_guests: number
  is_active: boolean
  groups: Group[]
}

function packageGallery(row?: Package | null): string[] {
  if (!row) return []
  if (row.gallery_images?.length) return row.gallery_images
  return row.photo_url ? [row.photo_url] : []
}
type Category = { id: string; name: string }

export function PackageList() {
  const query = useQuery({ queryKey: ["packages"], queryFn: () => api<Package[]>("/menu/packages") })
  const client = useQueryClient()
  return (
    <MasterTable
      crumbs={["Dashboard", "Menú", "Paquetes"]}
      title="Paquetes"
      description="Ofertas que el cliente arma desde la micro-landing."
      rows={query.data ?? []}
      searchText={(row) => `${row.name} ${row.category_name}`}
      createTo="/menu/packages/nuevo"
      createLabel="Nuevo paquete"
      columns={[
        { key: "index", label: "#", render: () => null },
        {
          key: "photo",
          label: "Imagen",
          render: (row) => <Avatar src={row.photo_url || undefined} name={row.name} className="h-12 w-12" />,
        },
        {
          key: "name",
          label: "Nombre",
          render: (row) => (
            <div>
              <p className="text-base font-semibold text-white">{row.name}</p>
              <p className="text-sm text-zinc-400">{row.category_name}</p>
            </div>
          ),
          exportValue: (row) => row.name,
        },
        {
          key: "category",
          label: "Categoría",
          render: (row) => <Chip variant="flat">{row.category_name}</Chip>,
          exportValue: (row) => row.category_name,
        },
        {
          key: "groups",
          label: "Variantes",
          render: (row) => <span className="font-semibold text-accent">{row.groups.length}</span>,
          exportValue: (row) => String(row.groups.length),
        },
        {
          key: "price",
          label: "Precio",
          render: (row) => (
            <span className="font-mono tabular-nums">
              {money(row.base_price_per_guest)}{" "}
              {row.pricing_type === "PER_EVENT"
                ? "por evento"
                : row.pricing_type === "PER_HOUR"
                  ? "por hora"
                  : row.pricing_type === "PER_UNIT"
                    ? "por pieza"
                    : "por invitado"}
            </span>
          ),
          exportValue: (row) => row.base_price_per_guest,
        },
        {
          key: "active",
          label: "Activo",
          render: (row) => (
            <div className="flex items-center gap-2">
              <Switch
                size="sm"
                isSelected={row.is_active}
                onValueChange={(value) => {
                  void api(`/menu/packages/${row.id}`, patchBody({ is_active: value })).then(() =>
                    client.invalidateQueries({ queryKey: ["packages"] }),
                  )
                }}
              />
              <StatusPill color={row.is_active ? "success" : "warning"}>
                {row.is_active ? "Activo" : "Inactivo"}
              </StatusPill>
            </div>
          ),
        },
        {
          key: "actions",
          label: "Acciones",
          className: "text-right",
          render: (row) => (
            <RowActions
              editTo={`/menu/packages/${row.id}`}
              summary={<p>{row.name} · {money(row.base_price_per_guest)}</p>}
              onDelete={async () => {
                await api(`/menu/packages/${row.id}`, { method: "DELETE" })
                await client.invalidateQueries({ queryKey: ["packages"] })
              }}
            />
          ),
        },
      ]}
    />
  )
}

export function PackageEditor({ packageId }: { packageId: string }) {
  const isNew = packageId === "nuevo"
  const navigate = useNavigate()
  const client = useQueryClient()
  const current = useQuery({
    queryKey: ["package", packageId],
    queryFn: () => api<Package>(`/menu/packages/${packageId}`),
    enabled: !isNew,
  })
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: () => api<Category[]>("/menu/categories"),
  })
  const recipes = useQuery({
    queryKey: ["recipes"],
    queryFn: () => api<RecipeOption[]>("/menu/recipes"),
  })
  const profile = useQuery({
    queryKey: ["business-profile-lite"],
    queryFn: () => api<{ requires_recipes: boolean; provider_types: string[] }>("/operations/profile"),
  })
  const row = current.data
  const [name, setName] = useState("")
  const [categoryId, setCategoryId] = useState("")
  const [description, setDescription] = useState("")
  const [price, setPrice] = useState("0")
  const [pricingType, setPricingType] = useState<Package["pricing_type"]>("PER_GUEST")
  const [minGuests, setMinGuests] = useState("20")
  const [active, setActive] = useState(true)
  const [gallery, setGallery] = useState<string[]>([])
  const [pendingItems, setPendingItems] = useState<GalleryItem[]>([])
  const [pendingFiles, setPendingFiles] = useState<File[]>([])
  const [groupName, setGroupName] = useState("")
  const [groupMin, setGroupMin] = useState("1")
  const [groupMax, setGroupMax] = useState("1")
  const [optionRecipe, setOptionRecipe] = useState("")
  const [error, setError] = useState("")
  const [hydrated, setHydrated] = useState(false)
  if (row && !hydrated) {
    setName(row.name)
    setCategoryId(row.category_id)
    setDescription(row.description)
    setPrice(row.base_price_per_guest)
    setPricingType(row.pricing_type)
    setMinGuests(String(row.min_guests))
    setActive(row.is_active)
    setGallery(packageGallery(row))
    setHydrated(true)
  }

  const previewItems: GalleryItem[] = isNew
    ? pendingItems
    : gallery.map((url, index) => ({ id: `${index}-${url}`, url }))

  const save = useMutation({
    mutationFn: async () => {
      const body = {
        name,
        category_id: categoryId,
        description,
        base_price_per_guest: price,
        pricing_type: pricingType,
        min_guests: pricingType === "PER_EVENT" || pricingType === "PER_HOUR" ? 1 : Number(minGuests),
        is_active: active,
      }
      if (isNew) {
        const created = await api<Package>("/menu/packages", {
          method: "POST",
          body: JSON.stringify(body),
        })
        for (const file of pendingFiles) {
          const form = new FormData()
          form.append("photo", file)
          await api<Package>(`/menu/packages/${created.id}/gallery`, {
            method: "POST",
            body: form,
          })
        }
        return created
      }
      return api<Package>(`/menu/packages/${packageId}`, patchBody(body))
    },
    onSuccess: async (saved) => {
      await client.invalidateQueries({ queryKey: ["packages"] })
      if (isNew) {
        pendingItems.forEach((item) => URL.revokeObjectURL(item.url))
        await navigate({ to: "/menu/packages/$packageId", params: { packageId: saved.id } })
        return
      }
      setGallery(packageGallery(saved))
      await current.refetch()
    },
    onError: (reason: Error) => setError(reason.message),
  })

  function reset() {
    setName(row?.name ?? "")
    setCategoryId(row?.category_id ?? "")
    setDescription(row?.description ?? "")
    setPrice(row?.base_price_per_guest ?? "0")
    setPricingType(row?.pricing_type ?? "PER_GUEST")
    setMinGuests(String(row?.min_guests ?? 20))
    setActive(row?.is_active ?? true)
    setGallery(packageGallery(row))
    pendingItems.forEach((item) => URL.revokeObjectURL(item.url))
    setPendingItems([])
    setPendingFiles([])
    setGroupName("")
    setGroupMin("1")
    setGroupMax("1")
    setOptionRecipe("")
    setError("")
  }

  return (
    <SettingsShell
      icon={<PackageIcon width={22} height={22} />}
      title={isNew ? "Nuevo paquete" : "Editar paquete"}
      description="Fotos, precio y publicación de la oferta en la micro-landing."
      onReset={reset}
    >
      <FormSection
        title="Fotografías del paquete (hasta 5 fotos)"
        description="El carrusel de la micro-landing usa estas fotos. La primera también aparece en el listado."
      >
        <GalleryManager
          items={previewItems}
          limit={5}
          onUpload={async (file) => {
            if (isNew) {
              const preview: GalleryItem = {
                id: `${Date.now()}-${file.name}`,
                url: URL.createObjectURL(file),
              }
              setPendingItems((current) => [...current, preview].slice(0, 5))
              setPendingFiles((current) => [...current, file].slice(0, 5))
              return
            }
            const body = new FormData()
            body.append("photo", file)
            const saved = await api<Package>(`/menu/packages/${packageId}/gallery`, {
              method: "POST",
              body,
            })
            setGallery(packageGallery(saved))
            await current.refetch()
            await client.invalidateQueries({ queryKey: ["packages"] })
          }}
          onRemove={async (item, index) => {
            if (isNew) {
              URL.revokeObjectURL(item.url)
              setPendingItems((current) => current.filter((_, position) => position !== index))
              setPendingFiles((current) => current.filter((_, position) => position !== index))
              return
            }
            const saved = await api<Package>(
              `/menu/packages/${packageId}/gallery/${index}`,
              { method: "DELETE" },
            )
            setGallery(packageGallery(saved))
            await current.refetch()
            await client.invalidateQueries({ queryKey: ["packages"] })
          }}
        />
      </FormSection>
      <FormSection
        title="Información comercial"
        description="Nombre, categoría y el texto que lee el cliente antes de pedir fecha."
      >
        <FormRow label="Nombre del paquete">
          <Input hideLabel label="Nombre del paquete" value={name} onValueChange={setName} />
        </FormRow>
        <FormRow label="Categoría">
          <Select
            hideLabel
            label="Categoría"
            selectedKeys={categoryId ? [categoryId] : []}
            onChange={(event) => setCategoryId(event.target.value)}
          >
            {(categories.data ?? []).map((item) => (
              <SelectItem id={item.id} key={item.id}>
                {item.name}
              </SelectItem>
            ))}
          </Select>
        </FormRow>
        <FormRow label="Descripción">
          <Textarea hideLabel label="Descripción comercial" value={description} onValueChange={setDescription} />
        </FormRow>
      </FormSection>
      <FormSection
        title="Precios y capacidad"
        description="El precio es por invitado. El mínimo evita cotizaciones por debajo de la operación."
      >
        <FormRow label="Tipo de cobro">
          <Select hideLabel label="Tipo de cobro" selectedKeys={[pricingType]} onChange={(event) => setPricingType(event.target.value as Package["pricing_type"])}>
            <SelectItem id="PER_GUEST">Por invitado</SelectItem>
            <SelectItem id="PER_EVENT">Por evento (paquete fijo)</SelectItem>
            <SelectItem id="PER_HOUR">Por hora</SelectItem>
            <SelectItem id="PER_UNIT">Por pieza/unidad</SelectItem>
          </Select>
        </FormRow>
        <FormRow label={pricingType === "PER_EVENT" ? "Precio por evento" : pricingType === "PER_HOUR" ? "Precio por hora" : pricingType === "PER_UNIT" ? "Precio por pieza/unidad" : "Precio por invitado"}>
          <Input hideLabel label="Precio base" value={price} onValueChange={setPrice} />
        </FormRow>
        {pricingType === "PER_EVENT" || pricingType === "PER_HOUR" ? null : (
          <FormRow label="Mínimo de invitados">
            <Input hideLabel label="Mínimo de invitados" type="number" value={minGuests} onValueChange={setMinGuests} />
          </FormRow>
        )}
      </FormSection>
      <FormSection
        title="Publicación"
        description="Un paquete inactivo deja de aparecer en la micro-landing."
      >
        <FormRow label="Visible">
          <div className="flex items-center gap-3">
            <Switch isSelected={active} onValueChange={setActive}>
              Activo en micro-landing
            </Switch>
            <StatusPill color={active ? "success" : "warning"}>
              {active ? "Activo" : "Inactivo"}
            </StatusPill>
          </div>
        </FormRow>
      </FormSection>
      {!isNew && profile.data?.requires_recipes !== false ? (
        <FormSection
          title="Variantes"
          description="Grupos de recetas que el cliente elige al armar el evento."
        >
          {(row?.groups ?? []).map((group) => (
            <VariantGroupCard
              key={group.id}
              group={group}
              recipes={recipes.data ?? []}
              optionRecipe={optionRecipe}
              onOptionRecipe={setOptionRecipe}
              onChanged={() => current.refetch()}
              onError={setError}
            />
          ))}
          <FormRow label="Nuevo grupo">
            <Input hideLabel label="Nuevo grupo" value={groupName} onValueChange={setGroupName} />
          </FormRow>
          <FormRow label="Mínimo">
            <Input hideLabel label="Mínimo" type="number" value={groupMin} onValueChange={setGroupMin} />
          </FormRow>
          <FormRow label="Máximo">
            <Input hideLabel label="Máximo" type="number" value={groupMax} onValueChange={setGroupMax} />
          </FormRow>
          <button
            type="button"
            className="rounded-full bg-accent px-6 py-2 text-base font-semibold text-accent-foreground"
            onClick={() => {
              void api(`/menu/packages/${packageId}/groups`, {
                method: "POST",
                body: JSON.stringify({
                  group_name: groupName,
                  min_choices: Number(groupMin),
                  max_choices: Number(groupMax),
                  is_fixed: false,
                }),
              }).then(() => current.refetch())
            }}
          >
            Agregar grupo
          </button>
        </FormSection>
      ) : null}
      {error ? <p className="py-4 text-sm text-rose-400">{error}</p> : null}
      <FormActions onSave={() => save.mutateAsync()} cancelTo="/menu/packages" saving={save.isPending} />
    </SettingsShell>
  )
}
