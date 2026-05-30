<script setup>
import { onMounted, reactive } from 'vue';
import { getLocalDateTime } from '../../utils/utils';

const props = defineProps({
    sheetData: {
        type: Object,
        default: () => ({
            start_date: '',
            end_date: '',
            client_id: '',
            job_id
        })
    }
})

const invoiceState = reactive({
    notes: '',
    paid: '',
    paid_at: '',
    start_time: '',
    end_time: '',
    client_id: '', 
    job_id: ''
})

onMounted(() => {
    const sheetKeys = Object.keys(props.sheetData)
    Object.keys(invoiceState).forEach(k => {
        if(sheetKeys.includes(k)) {
            if(k === 'start_time' || k === 'end_time') {
                console.log('WTAF?? ', getLocalDateTime(props.sheetData[k]))
                invoiceState[k] = getLocalDateTime(props.sheetData[k])
            } else {
                invoiceState[k] = props.sheetData[k]
            }
        }
    })
})
</script>

<template>
<div class="flex flex-col p-4">
    <div class="flex flex-row gap-6">
        <div class="flex flex-col">
            <FloatLabel
                variant="on"
                class="mb-6"
            >
                <DatePicker
                    id="start_time"
                    v-model="invoiceState.start_time"
                    disabled
                    class="min-w-30"
                />
                <label>Start Time</label>
            </FloatLabel> 
            <FloatLabel
                variant="on"
                class="mb-6"
            >
                <DatePicker
                    id="end_time"
                    v-model="invoiceState.end_time"
                    disabled
                    class="min-w-30"
                />
                <label>End Time</label>
            </FloatLabel> 
            <FloatLabel
                variant="on"
                class="mb-6"
            >
                <InputText
                    id="job_id"
                    v-model="invoiceState.job_id"
                    disabled
                    class="min-w-30"
                />
                <label>Job</label>
            </FloatLabel> 
        </div>
        <div class="flex flex-col">
            <FloatLabel
                variant="on"
                class="mb-6"
            >
                <InputText
                    id="client_id"
                    v-model="invoiceState.client_id"
                    disabled
                    class="min-w-30"
                />
                <label>Client</label>
            </FloatLabel> 
            <label 
                class="mb-2 text-xs"
                :class="invoiceState.paid ? 'text-sky-500' : ''"
            >
                Has this invoice been paid?
            </label>
            <ToggleSwitch
                id="paid"
                class="mb-8"
                v-model="invoiceState.paid"
            />
                <FloatLabel
                    variant="on"
                    class=""
                >
                <DatePicker
                    id="paid_at"
                    v-model="invoiceState.paid_at"
                    class="min-w-30"
                    :disabled="!invoiceState.paid"
                />
                <label>Date Paid</label>
            </FloatLabel> 
        </div>
    </div>
</div>
</template>