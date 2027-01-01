tinymce.init({
  selector: '#doc', license_key: 'gpl', language: 'ru', height: '100%', resize: false, promotion: false, branding: false,
  skin: 'oxide-dark', content_css: 'dark',
  plugins: 'advlist anchor autolink autosave charmap code codesample directionality fullscreen image insertdatetime link lists media nonbreaking pagebreak preview quickbars save searchreplace table visualblocks visualchars wordcount',
  menubar: 'file edit view insert format tools table',
  toolbar: 'undo redo | blocks fontfamily fontsize | bold italic underline strikethrough forecolor backcolor | alignleft aligncenter alignright alignjustify | bullist numlist outdent indent | link image table | searchreplace fullscreen preview',
  autosave_interval: '10s', autosave_prefix: 'nox-writer-', autosave_restore_when_empty: true, autosave_retention: '525600m',
});
