<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import edition from './cards.generated.json'

const selected = ref(0)
const route = computed(() => edition.routes[selected.value])
const paragraph = edition.review
  ? '核对已有方案、代码、结果和论文。按结论查证据，按模型选图表，再对照最终稿验收。'
  : '从题面和数据出发，按研究任务查方法，设计基线与验证，再把结果写进论文。'
const workflow = edition.review
  ? ['定位结论与结果', '复核验证与口径', '安排论文图表']
  : ['明确问题与数据', '选模型与基线', '验证并交付']
</script>

<template>
  <div class="book-home-content">
    <header class="book-intro">
      <div>
        <h1>{{ edition.title }}</h1>
        <p>{{ paragraph }}</p>
        <div class="book-actions">
          <a class="book-primary" :href="withBase(edition.review ? '/figures.html' : '/methods.html')">
            {{ edition.review ? '按模型查图表' : '查找方法卡' }}
          </a>
          <a class="book-secondary" :href="withBase('/downloads/' + edition.archive)">下载 Skill ZIP</a>
        </div>
      </div>
      <aside class="workflow-panel" aria-label="工作顺序">
        <a class="edition-link" :href="withBase('/download.html')">v{{ edition.version }} · {{ edition.cards.length }} 张方法卡</a>
        <ol>
          <li v-for="item in workflow" :key="item">{{ item }}</li>
        </ol>
      </aside>
    </header>

    <section class="book-section" aria-labelledby="task-title">
      <h2 id="task-title">按任务查阅</h2>
      <div class="task-layout">
        <div class="task-options" role="group" aria-label="当前任务">
          <button v-for="(item, index) in edition.routes" :key="item.title" type="button"
            :aria-pressed="selected === index" aria-controls="reading-path"
            @click="selected = index">{{ item.title }}</button>
        </div>
        <div id="reading-path" class="reading-path" aria-live="polite">
          <h3>{{ route.title }}</h3>
          <p>{{ route.summary }}</p>
          <ul>
            <li v-for="link in route.links" :key="link.link"><a :href="withBase(link.link)">{{ link.title }}</a></li>
          </ul>
          <p class="reading-check"><strong>先核对</strong> {{ route.check }}</p>
        </div>
      </div>
    </section>

    <section class="book-section" aria-labelledby="method-title">
      <div class="section-title">
        <h2 id="method-title">方法卡分类</h2>
        <a :href="withBase('/methods.html')">全部 {{ edition.cards.length }} 张</a>
      </div>
      <div class="subject-grid">
        <a v-for="group in edition.groups" :key="group.id" :href="withBase('/methods.html#' + group.id)">
          <strong>{{ group.label }}</strong>
          <span>{{ group.note }}</span>
        </a>
      </div>
    </section>
  </div>
</template>
