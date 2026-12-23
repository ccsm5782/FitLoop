<script setup>
import { onMounted, ref } from 'vue'

import {
  createComment,
  deleteComment,
  errorMessage,
  getComments,
  updateComment,
} from '@/api/community'

const props = defineProps({
  postId: { type: Number, required: true },
  currentUserId: { type: Number, default: null },
})
const emit = defineEmits(['count-change'])

const comments = ref([])
const newContent = ref('')
const editingId = ref(null)
const editingContent = ref('')
const savingEdit = ref(false)
const loading = ref(false)
const submitting = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  try {
    comments.value = (await getComments(props.postId)).data
  } catch (e) {
    error.value = errorMessage(e, '댓글을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!newContent.value.trim() || submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    const { data } = await createComment(props.postId, newContent.value)
    comments.value.push(data)
    newContent.value = ''
    emit('count-change', comments.value.length)
  } catch (e) {
    error.value = errorMessage(e, '댓글을 작성하지 못했습니다.')
  } finally {
    submitting.value = false
  }
}

// 저장할 때 created_at과 updated_at이 1초 넘게 다르면 수정한 댓글로 본다
const isEdited = (comment) => new Date(comment.updated_at) - new Date(comment.created_at) > 1000
const formatTime = (value) =>
  new Date(value).toLocaleString('ko-KR', { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' })

function startEdit(comment) {
  editingId.value = comment.id
  editingContent.value = comment.content
  error.value = ''
}

function cancelEdit() {
  editingId.value = null
  error.value = ''
}

async function saveEdit(comment) {
  if (!editingContent.value.trim() || savingEdit.value) return
  // 바뀐 게 없으면 요청하지 않고 닫는다
  if (editingContent.value === comment.content) {
    cancelEdit()
    return
  }
  savingEdit.value = true
  error.value = ''
  try {
    const { data } = await updateComment(comment.id, editingContent.value)
    Object.assign(comment, data)
    editingId.value = null
  } catch (e) {
    error.value = errorMessage(e, '댓글을 수정하지 못했습니다.')
  } finally {
    savingEdit.value = false
  }
}

async function remove(comment) {
  if (!confirm('댓글을 삭제할까요?')) return
  try {
    await deleteComment(comment.id)
    comments.value = comments.value.filter((item) => item.id !== comment.id)
    emit('count-change', comments.value.length)
  } catch (e) {
    error.value = errorMessage(e, '댓글을 삭제하지 못했습니다.')
  }
}

onMounted(load)
</script>

<template>
  <section class="comments" aria-labelledby="comments-title">
    <h2 id="comments-title">댓글 <span>{{ comments.length }}</span></h2>

    <form class="new" @submit.prevent="submit">
      <textarea v-model="newContent" maxlength="500" rows="2" placeholder="응원의 한마디를 남겨 보세요" aria-label="댓글 쓰기" />
      <button class="btn primary" :disabled="submitting || !newContent.trim()">{{ submitting ? '등록 중...' : '등록' }}</button>
    </form>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">불러오는 중...</p>
    <p v-else-if="!comments.length" class="muted empty">첫 댓글을 남겨 보세요.</p>

    <ul v-if="comments.length">
      <li v-for="comment in comments" :key="comment.id">
        <span class="avatar" aria-hidden="true">{{ comment.author.nickname.slice(0, 1) }}</span>
        <div class="body">
          <div class="meta">
            <strong>{{ comment.author.nickname }}</strong>
            <span class="time">{{ formatTime(comment.created_at) }}<template v-if="isEdited(comment)"> · 수정됨</template></span>
            <span v-if="comment.author.id === props.currentUserId && editingId !== comment.id" class="tools">
              <button type="button" class="text" @click="startEdit(comment)">수정</button>
              <button type="button" class="text danger" @click="remove(comment)">삭제</button>
            </span>
          </div>
          <form v-if="editingId === comment.id" class="edit" @submit.prevent="saveEdit(comment)" @keydown.esc="cancelEdit">
            <textarea v-model="editingContent" maxlength="500" rows="2" aria-label="댓글 수정" />
            <div class="edit-actions">
              <button type="button" class="btn small" :disabled="savingEdit" @click="cancelEdit">취소</button>
              <button class="btn small primary" :disabled="!editingContent.trim() || savingEdit">{{ savingEdit ? '저장 중...' : '저장' }}</button>
            </div>
          </form>
          <p v-else class="content">{{ comment.content }}</p>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.comments { display: grid; gap: 14px; margin-top: 16px; padding: 22px 24px; background: #fff; border: 1px solid #d0d5dd; border-radius: 16px; }
h2 { color: #101828; font-size: 1.1rem; }
h2 span { color: #175cd3; }
p { margin: 0; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn.small { height: 34px; padding: 0 12px; font-size: 0.88rem; }
.btn:focus-visible, .text:focus-visible, textarea:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

textarea {
  box-sizing: border-box; width: 100%; padding: 10px 12px; border: 1px solid #d0d5dd; border-radius: 10px;
  font: inherit; line-height: 1.5; resize: vertical;
}
.new { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: start; gap: 8px; }

ul { display: grid; margin: 0; padding: 0; list-style: none; }
li { display: flex; gap: 12px; padding: 14px 0; border-top: 1px solid #eaecf0; }
.avatar {
  display: grid; flex-shrink: 0; place-items: center; width: 34px; height: 34px; border-radius: 50%;
  background: #f2f4f7; color: #475467; font-size: 0.88rem; font-weight: 700;
}
.body { display: grid; flex: 1; gap: 4px; min-width: 0; }
.meta { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; color: #344054; font-size: 0.92rem; }
.time { color: #667085; font-size: 0.82rem; }
.tools { display: flex; gap: 10px; margin-left: auto; }
.text { padding: 0; background: none; border: none; color: #475467; font: inherit; font-size: 0.85rem; cursor: pointer; }
.text:hover { color: #175cd3; text-decoration: underline; }
.text.danger:hover { color: #b42318; }
.content { color: #344054; line-height: 1.6; white-space: pre-line; overflow-wrap: anywhere; }
.edit { display: grid; gap: 8px; }
.edit-actions { display: flex; justify-content: flex-end; gap: 6px; }

.muted { color: #667085; font-size: 0.9rem; }
.empty { padding: 6px 0 2px; }
.error { color: #b42318; white-space: pre-line; }

@media (max-width: 560px) {
  .comments { padding: 18px; }
}
</style>
