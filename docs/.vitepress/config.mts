import { defineConfig } from 'vitepress'
import { readFileSync } from 'node:fs'
import portal from './portal.json'
import { tokenize } from './theme/search.mjs'

const release = JSON.parse(readFileSync(new URL('../../publication.json', import.meta.url), 'utf8'))
const siteId = release.name
const base = `/${release.repository}/`
const site = portal.sites.find(s => s.id === siteId)!
const review = siteId === 'math-modeling-review'
const other = portal.sites.find(s => s.id !== siteId)!
const url = (id: string, path: string) => id === siteId ? path : `${portal.origin}/${portal.sites.find(s => s.id === id)!.repository}${path}`
function item(text: string, link: string) {
  return { text, link, target: '_self', rel: '' }
}
const localContents = review
  ? [item('模型与论文图表', '/figures.html'), item('模型审查与验证', '/catalog.html#audit'), item('论文与交付', '/catalog.html#delivery')]
  : [item('基础方法', '/catalog.html#foundation'), item('进阶模型', '/catalog.html#advanced'), item('验证与交付', '/catalog.html#delivery')]
const components = new Map([
  ['index.md', ['::portal-home::', 'BookHome']],
  ['methods.md', ['::portal-methods::', 'MethodDirectory']],
  ['figures.md', ['::portal-figures::', 'FigureFinder']],
])

export default defineConfig({
  lang: 'zh-CN',
  title: site.label,
  description: site.description,
  base,
  cleanUrls: false,
  appearance: false,
  lastUpdated: false,
  head: [['meta', { name: 'theme-color', content: '#ffffff' }]],
  markdown: {
    math: true,
    lineNumbers: false,
    config(md) {
      md.set({ html: false })
      md.block.ruler.before('paragraph', 'portal_component', (state, start, _end, silent) => {
        const entry = components.get(state.env.relativePath)
        const line = state.src.slice(state.bMarks[start] + state.tShift[start], state.eMarks[start])
        if (!entry || line !== entry[0]) return false
        if (!silent) {
          state.push('portal_component', '', 0).content = entry[1]
          state.line = start + 1
        }
        return true
      })
      md.renderer.rules.portal_component = (tokens, index) => `<${tokens[index].content} />\n`
    }
  },
  themeConfig: {
    siteTitle: site.label,
    nav: [
      item('方法卡目录', '/methods.html'),
      review ? item('模型与图表', '/figures.html') : item('模型与图表', url(other.id, '/figures.html')),
      item(other.label, url(other.id, '/')),
      item('下载 Skill', '/download.html'),
    ],
    sidebar: [
      { text: site.label, items: [item('首页', '/'), item('方法卡目录', '/methods.html'), ...localContents, item('全部资源', '/catalog.html')] },
      { text: '安装与资料', items: [item('下载 Skill', '/download.html'), item('使用指南', '/guide.html'), item('来源与许可', '/about.html')] },
      { text: '关联手册', items: [item(other.label, url(other.id, '/')), item('数据分析方法与图表指南', 'https://strider002.github.io/data-chart-guide/')] },
    ],
    outline: { level: [2, 3], label: '本页目录' },
    docFooter: { prev: '上一篇', next: '下一篇' },
    sidebarMenuLabel: '导航',
    returnToTopLabel: '返回顶部',
    darkModeSwitchLabel: '外观',
    lightModeSwitchTitle: '切换到浅色',
    darkModeSwitchTitle: '切换到深色',
    skipToContentLabel: '跳到正文',
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: { tokenize },
          searchOptions: { fuzzy: 0.2, prefix: true, combineWith: 'AND' }
        },
        translations: {
          button: { buttonText: '搜索手册', buttonAriaLabel: '搜索手册' },
          modal: {
            displayDetails: '显示详细结果', resetButtonTitle: '清空搜索',
            backButtonTitle: '关闭搜索', noResultsText: '没有找到结果',
            footer: { selectText: '选择', selectKeyAriaLabel: '回车', navigateText: '切换', navigateUpKeyAriaLabel: '向上', navigateDownKeyAriaLabel: '向下', closeText: '关闭', closeKeyAriaLabel: 'Esc' }
          }
        }
      }
    },
    socialLinks: [{ icon: 'github', link: `https://github.com/${portal.owner}/${release.repository}`, ariaLabel: '当前 Skill 的 GitHub 仓库' }],
    footer: {
      message: '原创文档 CC BY 4.0 · 软件 MIT · 非赛事官方项目',
      copyright: 'Copyright © 2026 Strider002'
    }
  }
})
