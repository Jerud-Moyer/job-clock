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