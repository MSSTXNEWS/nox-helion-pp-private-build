/* Пустое поле у кнопки «Добавить/Создать»: не молчим — подсказка и фокус в поле. */
export function need(input, text) {
  import('../kits/nox-toast.js').then((m) => m.toast(text, 'warning'));
  input?.focus?.();
}
