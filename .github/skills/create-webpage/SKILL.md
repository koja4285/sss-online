---
name: create-webpage
description: >
  Create or modify a React/TypeScript page in frontend/ following the existing project pattern.
  Use when adding a page, a form (POST/PUT), an API call, or a type definition.
  Read the reference pages first and copy their structure.
---

# Create Webpage

Reference pages (read before writing):
- **Read / list page:** `frontend/src/pages/student/StudentDashboard.tsx`
- **Create / form page (POST):** `frontend/src/pages/admin/users/AdminUserAdd.tsx`

## Layering

| What | Where | Rule |
|------|-------|------|
| Page | `src/pages/{role}/{domain}/{PageName}.tsx` | PascalCase, `export default function`. UI + state only. |
| API call | `src/api/{role}{Domain}Api.ts` | One function per call, typed, returns `response.data`. No `axios` in pages. |
| Path | `src/api/endpoints.ts` | Add to `endpoints`. No `/api/v1`. Dynamic paths are functions. |
| Types | `src/types/{domain}.ts` | Request and response types. Never define them inside a page or api file. |
| Route | `src/routes.tsx` | Register the page under its layout route. |

Pages never call `apiClient` directly and never hard-code URLs.

## Steps

1. **Types** in `types/{domain}.ts` (camelCase fields, matching the backend `CamelModel`):
   ```ts
   export interface UserCreate { username: string; realName: string; ... }
   ```
2. **Endpoint** in `api/endpoints.ts`:
   ```ts
   adminUsers: "/admin/users",
   adminUserDetail: (key: string) => `/admin/users/${key}`,
   ```
3. **API function** in `api/{role}{Domain}Api.ts`, always typed on both sides:
   ```ts
   export const createUser = async (data: UserCreate): Promise<User> => {
       const response = await apiClient.post<User>(endpoints.adminUsers, data)
       return response.data
   }
   ```
4. **Page** (patterns below).
5. **Route** in `routes.tsx` (`new Route({ getParentRoute, path, component })`). Admin and student routes go under their layout routes, which use `requireAuth`.

## Read page pattern (StudentDashboard)

- `useState` for data + `loading` (start `true`).
- Load everything in one `useEffect`, using `Promise.all` for independent calls and `Promise.allSettled` for per-item calls that may fail individually.
- `try / catch / finally`: `finally` sets `loading` to `false`. A 401 is handled by the `apiClient` interceptor, so the catch can stay empty with a comment.
- Show a spinner while loading (`material-symbols-outlined animate-spin` + `progress_activity`), and an explicit empty state (icon + message) for empty lists.
- Derive values (maps, sets, labels) in the render body; do not duplicate them in state.
- Navigate with `useNavigate` from `@tanstack/react-router` (`navigate({ to, params })`).

## Form page pattern (AdminUserAdd)

- `useState<XxxCreate>` for the form, plus `saving`. Update with `setForm({ ...form, field: value })`.
- `handleSubmit`:
  1. Validate required fields first; `toast.error('...')` and `return` on failure.
  2. `setSaving(true)`, `await createXxx(form)`.
  3. `toast.success('...')`, then `navigate({ to: '/admin/xxx' })`.
  4. `catch (err: any)`: `toast.error(err.response?.data?.detail || '登録に失敗しました')`.
  5. `finally`: `setSaving(false)`.
- Disable the submit button while `saving` and switch its label (`保存` / `登録中...`).
- Page layout: header (back button, title, cancel/save), two-column grid of `<section>` cards, and a sticky mobile bottom bar with the same buttons.
- Select options (e.g. `gradeOptions`) live as a constant at the top of the file; enums come from `types/` (e.g. `Role`).

## Style rules (from `.github/copilot-instructions.md`)

- Tailwind CSS only, using the existing theme tokens (`bg-surface-container-lowest`, `text-primary`, `font-headline`, ...). Avoid inline styles unless unavoidable.
- Messages via `react-toastify` (`toast.success` / `toast.error`), in Japanese.
- Icons use `<span className="material-symbols-outlined">name</span>` as in the existing pages.
- Mobile-first and responsive (`md:`, `lg:`); add bottom padding (`pb-20 md:pb-0`) when a fixed bottom nav is shown.
- Variables, functions and props in camelCase; components and files in PascalCase.

## Checklist

- [ ] No type defined in a page or api file
- [ ] No `/api/v1` and no URL string in a page
- [ ] Loading, empty and error states handled
- [ ] Success/error shown via toast
- [ ] Route registered; `npm run build` (or `tsc`) passes in `frontend/`
