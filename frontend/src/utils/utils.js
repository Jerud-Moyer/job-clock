export const getLocalDateTime = (isoDate) => {
    const hasZ = isoDate.charAt(isoDate.length -1) === 'Z'
    
    if(hasZ) {
        return new Date(isoDate)
    }
    return new Date(`${isoDate}Z`) // add the Z so JS knows it's UTC
}

export const getReadableDate = (isoDate) => {
    const localDateTime = getLocalDateTime(isoDate)
    const dateHere = localDateTime.toLocaleDateString()
    const timeHere = localDateTime.toLocaleTimeString()
    return `${dateHere} - ${timeHere}`
}

const moneyFormatter = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })

export const formatMoney = (amount) => moneyFormatter.format(Number(amount || 0))

export const formatHours = (hours) => Number(hours || 0).toFixed(2)

// API datetimes are naive UTC; show them as a local date.
export const formatDate = (isoDate) => (
    isoDate ? getLocalDateTime(isoDate).toLocaleDateString() : ''
)

// Plain YYYY-MM-DD dates (e.g. due_date) have no time or zone: don't shift them.
export const formatPlainDate = (ymd) => {
    if (!ymd) return ''
    const [y, m, d] = ymd.split('-').map(Number)
    return new Date(y, m - 1, d).toLocaleDateString()
}

// Date object -> 'YYYY-MM-DD' in local time (for date-only fields like due_date).
export const toPlainDate = (date) => {
    if (!date) return null
    const d = new Date(date)
    const pad = (n) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export const entryHours = (entry) => (
    (getLocalDateTime(entry.end_time) - getLocalDateTime(entry.start_time)) / 3600000
)

export const invoiceStatusSeverity = {
    draft: 'secondary',
    issued: 'warn',
    paid: 'success',
    void: 'danger'
}
