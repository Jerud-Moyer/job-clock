<script setup>
import { computed, ref } from 'vue';
import FilteredEntriesForm from '../components/forms/FilterEntriesForm.vue'
import clockApi from '../utils/api/clock'
import EntryList from '../components/lists/EntryList.vue';
import InvoiceForm from '../components/forms/InvoiceForm.vue';
import InvoiceList from '../components/lists/InvoiceList.vue';
import InvoiceDetail from '../components/InvoiceDetail.vue';
import { getLocalDateTime } from '../utils/utils';

const tabsValue = ref('0')
const entries = ref([])
const totalHours = ref(null)
const lastSearch = ref(null)
const showInvoiceForm = ref(false)
const selectedInvoiceId = ref(null)
const invoiceListKey = ref(0)

const handleGetFilteredEntries = (filterData) => {
    clockApi.getFilteredEntries(filterData)
        .then(({ time_entries, total_hours }) => {
            entries.value = time_entries
            totalHours.value = total_hours.includes('.')
                ? total_hours.slice(0, total_hours.indexOf('.'))
                : total_hours
            lastSearch.value = filterData
        })
}

const refreshSearch = () => {
    if(lastSearch.value) {
        handleGetFilteredEntries(lastSearch.value)
    }
}

// What the draft will be created from: the searched client + period.
// If the search had no dates, fall back to the span of the entries shown.
const invoiceDraftData = computed(() => {
    if (!entries.value.length) return null
    const first = entries.value[0]
    const toIso = (t) => getLocalDateTime(t).toISOString()
    const starts = entries.value.map(e => toIso(e.start_time)).sort()
    const ends = entries.value.map(e => toIso(e.end_time)).sort()
    return {
        clientId: lastSearch.value?.client_id || first.client_id,
        clientName: first.client_name,
        startDate: lastSearch.value?.start_time || starts[0],
        endDate: lastSearch.value?.end_time || ends[ends.length - 1]
    }
})

const handleInvoiceCreated = (invoice) => {
    showInvoiceForm.value = false
    selectedInvoiceId.value = invoice.id
    invoiceListKey.value++
    refreshSearch()
    tabsValue.value = '2'
}

const handleSelectInvoice = (id) => {
    selectedInvoiceId.value = id
    tabsValue.value = '2'
}

const handleInvoiceChanged = () => {
    invoiceListKey.value++
    refreshSearch()
}

const handleInvoiceDeleted = () => {
    selectedInvoiceId.value = null
    handleInvoiceChanged()
    tabsValue.value = '1'
}
</script>

<template>
<!-- Fixed width (like Clients/Jobs) so switching tabs doesn't resize the page:
     #app shrink-wraps its content, so w-full alone would follow the active panel. -->
<div class="flex flex-col justify-center w-[min(1232px,calc(100vw-3rem))]">
    <p class="text-3xl text-left px-6 mb-6">Time Sheets & Invoices</p>
    <Tabs v-model:value="tabsValue" class="rounded-lg w-full">
        <TabList>
            <Tab value="0">Time Sheet</Tab>
            <Tab value="1">Invoice List</Tab>
            <Tab value="2">Manage Invoice</Tab>
        </TabList>
        <TabPanels>
            <TabPanel value="0">
                <FilteredEntriesForm
                    @get-filtered-entries="(payload) => handleGetFilteredEntries(payload)"
                    class="mb-10"
                />
                <EntryList
                    table-header="Time Entries"
                    :entries="entries"
                    :total-hours="totalHours"
                    :for-sheets="true"
                    @refresh-list="refreshSearch"
                    @show-invoice-form="showInvoiceForm = true"
                />
                <Dialog
                    v-model:visible="showInvoiceForm"
                    header="Create Draft Invoice"
                    modal
                    close-on-escape
                >
                    <InvoiceForm
                        v-if="invoiceDraftData"
                        v-bind="invoiceDraftData"
                        @created="handleInvoiceCreated"
                        @action-canceled="showInvoiceForm = false"
                    />
                </Dialog>
            </TabPanel>
            <TabPanel value="1" class="flex w-full">
                <InvoiceList
                    :refresh-key="invoiceListKey"
                    @select-invoice="handleSelectInvoice"
                />
            </TabPanel>
            <TabPanel value="2">
                <InvoiceDetail
                    :invoice-id="selectedInvoiceId"
                    @changed="handleInvoiceChanged"
                    @deleted="handleInvoiceDeleted"
                />
            </TabPanel>
        </TabPanels>
    </Tabs>
</div>
</template>
