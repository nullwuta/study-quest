/**
 * Copie para config.js e preencha o Client ID do Google Cloud.
 * Escopo usado: https://www.googleapis.com/auth/drive.file
 * (só arquivos criados/abertos por este app)
 *
 * NÃO use o client_secret.json do youtube-cursor — crie um OAuth
 * "Aplicativo da Web" separado no Google Cloud Console.
 */
window.STUDY_QUEST_CONFIG = {
  GOOGLE_CLIENT_ID: "SEU_CLIENT_ID.apps.googleusercontent.com",
  /** Origens autorizadas no Console: http://localhost:8765 */
  DRIVE_FOLDER_NAME: "StudyQuest",
  DEBOUNCE_MS: 1200
};
