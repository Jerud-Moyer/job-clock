// Every helper resolves to the JSON body; check `.error` like the other api modules.
const request = async (url, method = 'GET', body) => {
    try {
        const res = await fetch(`/api/invoices${url}`, {
            method,
            headers: body ? { 'Content-Type': 'application/json' } : undefined,
            body: body ? JSON.stringify(body) : undefined
        })
        return await res.json()
    } catch (err) {
        console.error(`Invoice API problem (${method} ${url}): `, err)
        throw err
    }
}

const browserTimeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone

// { client_id, start_date, end_date, notes?, detail_level? }
const createDraft = (data) => request('/create-draft', 'POST', data)

// filters: { status?, client_id? }
const getInvoices = (filters = {}) => {
    const params = new URLSearchParams(
        Object.entries(filters).filter(([, v]) => v !== null && v !== undefined && v !== '')
    )
    const qs = params.toString()
    return request(`/get-invoices${qs ? `?${qs}` : ''}`)
}

const getInvoice = (id) => request(`/get-invoice/${id}`)

// { notes?, due_date?, detail_level? }
const updateInvoice = (id, data) => request(`/update-invoice/${id}`, 'PUT', data)

const refreshDraft = (id) => request(`/refresh-draft/${id}`, 'POST')
const addEntry = (id, entryId) => request(`/${id}/add-entry/${entryId}`, 'POST')
const removeEntry = (id, entryId) => request(`/${id}/remove-entry/${entryId}`, 'POST')

// { due_date? }
const issueInvoice = (id, data = {}) => request(`/issue-invoice/${id}`, 'POST', data)

// { paid_at? }
const markPaid = (id, data = {}) => request(`/mark-paid/${id}`, 'POST', data)

const voidInvoice = (id) => request(`/void-invoice/${id}`, 'POST')
const deleteDraft = (id) => request(`/delete-draft/${id}`, 'DELETE')
const getUnbilledSummary = () => request('/unbilled-summary')

const pdfUrl = (id, { download = false } = {}) => {
    const params = new URLSearchParams({ tz: browserTimeZone() })
    if (download) params.set('download', '1')
    return `/api/invoices/get-invoice-pdf/${id}?${params}`
}

export default {
    createDraft,
    getInvoices,
    getInvoice,
    updateInvoice,
    refreshDraft,
    addEntry,
    removeEntry,
    issueInvoice,
    markPaid,
    voidInvoice,
    deleteDraft,
    getUnbilledSummary,
    pdfUrl
}
