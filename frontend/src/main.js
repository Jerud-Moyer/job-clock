import { createApp } from 'vue'
import './main.css'
import App from './App.vue'
import router from './router'
import PrimeVue from "primevue/config"
import primeTheme from "./theme.js"
import ToastService from 'primevue/toastservice'
import ConfirmationService from 'primevue/confirmationservice'
import Tooltip from 'primevue/tooltip'
import { installSessionExpiryHandler } from './utils/auth'

installSessionExpiryHandler(router)

const app = createApp(App)
app.use(router)
app.use(ToastService)
app.use(ConfirmationService)
app.directive('tooltip', Tooltip)
app.use(PrimeVue, {
	
	theme: {
		preset: primeTheme,
		options: {
			darkModeSelector: "system",
			cssLayer: {
				name: "primevue",
				order: "theme, base, primevue",
			} 
		},
	},
})

app.mount('#app')
