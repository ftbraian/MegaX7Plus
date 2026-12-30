// Copia um texto. Sem permissao do navegador, seleciona o campo para a pessoa copiar. Devolve se copiou
export async function copiar(texto, campo) {
  try { await navigator.clipboard.writeText(texto); return true; } catch {}
  if (campo.select) campo.select(); else getSelection().selectAllChildren(campo);
  try { return document.execCommand('copy'); } catch { return false; }
}
