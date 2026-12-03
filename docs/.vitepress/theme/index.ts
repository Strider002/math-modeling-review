import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import BookHome from './BookHome.vue'
import FigureFinder from './FigureFinder.vue'
import MethodDirectory from './MethodDirectory.vue'
import './style.css'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('BookHome', BookHome)
    app.component('MethodDirectory', MethodDirectory)
    app.component('FigureFinder', FigureFinder)
  },
} satisfies Theme
