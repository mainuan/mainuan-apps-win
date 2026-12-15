"""Translations for Mainuan APPS WIN.

Languages: English (source), European Portuguese, Brazilian Portuguese, Spanish, French.
The UI language always follows the system language (no manual selector).
"""
from gi.repository import GLib

# key (English) -> (pt-PT, pt-BR, es, fr)
_T = {
    'Add Windows app': (
        'Adicionar app Windows', 'Adicionar app do Windows',
        'Añadir app de Windows', 'Ajouter une application Windows'),
    "No Windows apps installed.\nClick '+' or drop an .exe / .msi file here.": (
        "Nenhuma app Windows instalada.\nClique em '+' ou largue aqui um ficheiro .exe / .msi.",
        "Nenhum app do Windows instalado.\nClique em '+' ou solte aqui um arquivo .exe / .msi.",
        "No hay apps de Windows instaladas.\nPulsa '+' o suelta aquí un archivo .exe / .msi.",
        "Aucune application Windows installée.\nCliquez sur '+' ou déposez ici un fichier .exe / .msi."),
    'Run': ('Executar', 'Executar', 'Ejecutar', 'Lancer'),
    'Uninstall': ('Desinstalar', 'Desinstalar', 'Desinstalar', 'Désinstaller'),
    'Cancel': ('Cancelar', 'Cancelar', 'Cancelar', 'Annuler'),
    'Close': ('Fechar', 'Fechar', 'Cerrar', 'Fermer'),
    'OK': ('OK', 'OK', 'Aceptar', 'OK'),
    'Error': ('Erro', 'Erro', 'Error', 'Erreur'),
    'Quit': ('Sair', 'Sair', 'Salir', 'Quitter'),
    'Select a Windows installer': (
        'Selecione um instalador do Windows', 'Selecione um instalador do Windows',
        'Selecciona un instalador de Windows', 'Sélectionnez un installateur Windows'),
    'Windows installers (EXE, MSI)': (
        'Instaladores Windows (EXE, MSI)', 'Instaladores do Windows (EXE, MSI)',
        'Instaladores de Windows (EXE, MSI)', 'Installateurs Windows (EXE, MSI)'),
    'All files': ('Todos os ficheiros', 'Todos os arquivos', 'Todos los archivos', 'Tous les fichiers'),
    'Uninstall {name}?': (
        'Desinstalar {name}?', 'Desinstalar {name}?', '¿Desinstalar {name}?', 'Désinstaller {name} ?'),
    'The app and all of its data will be removed. This cannot be undone.': (
        'A app e todos os seus dados serão removidos. Esta ação não pode ser desfeita.',
        'O app e todos os seus dados serão removidos. Esta ação não pode ser desfeita.',
        'La app y todos sus datos se eliminarán. Esta acción no se puede deshacer.',
        "L'application et toutes ses données seront supprimées. Cette action est irréversible."),
    'Installing {name}': (
        'A instalar {name}', 'Instalando {name}', 'Instalando {name}', 'Installation de {name}'),
    'Uninstalling {name}': (
        'A desinstalar {name}', 'Desinstalando {name}', 'Desinstalando {name}', 'Désinstallation de {name}'),
    '{n} more waiting in the queue': (
        'Mais {n} na fila de espera', 'Mais {n} na fila de espera',
        '{n} más en la cola de espera', "{n} de plus dans la file d'attente"),
    'Show details': ('Mostrar detalhes', 'Mostrar detalhes', 'Mostrar detalles', 'Afficher les détails'),
    'Installation complete': (
        'Instalação concluída', 'Instalação concluída', 'Instalación completada', 'Installation terminée'),
    '{name} was installed and added to the system menu.': (
        '{name} foi instalada e adicionada ao menu do sistema.',
        '{name} foi instalado e adicionado ao menu do sistema.',
        '{name} se instaló y se añadió al menú del sistema.',
        '{name} a été installée et ajoutée au menu du système.'),
    'Installation failed': (
        'A instalação falhou', 'A instalação falhou', 'La instalación falló', "L'installation a échoué"),
    'An installation is in progress. Quit and cancel it?': (
        'Há uma instalação em curso. Sair e cancelá-la?', 'Há uma instalação em andamento. Sair e cancelá-la?',
        'Hay una instalación en curso. ¿Salir y cancelarla?',
        "Une installation est en cours. Quitter et l'annuler ?"),
    'Only .exe and .msi files are supported.': (
        'Apenas são suportados ficheiros .exe e .msi.', 'Apenas arquivos .exe e .msi são suportados.',
        'Solo se admiten archivos .exe y .msi.', 'Seuls les fichiers .exe et .msi sont pris en charge.'),
    'Preparing {name} for first use…': (
        'A preparar {name} para a primeira utilização…', 'Preparando {name} para o primeiro uso…',
        'Preparando {name} para el primer uso…', 'Préparation de {name} pour la première utilisation…'),
    'Could not start {name}.': (
        'Não foi possível iniciar {name}.', 'Não foi possível iniciar {name}.',
        'No se pudo iniciar {name}.', 'Impossible de lancer {name}.'),
    'Install and manage Windows apps (EXE / MSI) on Linux using WINE.': (
        'Instale e gira apps Windows (EXE / MSI) no Linux com o WINE.',
        'Instale e gerencie apps do Windows (EXE / MSI) no Linux com o WINE.',
        'Instala y gestiona apps de Windows (EXE / MSI) en Linux con WINE.',
        'Installez et gérez des applications Windows (EXE / MSI) sous Linux avec WINE.'),
    'Windows application': (
        'Aplicação Windows', 'Aplicativo do Windows', 'Aplicación de Windows', 'Application Windows'),
    'Protected folder': ('Pasta protegida', 'Pasta protegida', 'Carpeta protegida', 'Dossier protégé'),
    'Installed {date}': (
        'Instalada em {date}', 'Instalado em {date}', 'Instalada el {date}', 'Installée le {date}'),
    'About': ('Acerca', 'Sobre', 'Acerca de', 'À propos'),
    'Created by': ('Criador', 'Criador', 'Creador', 'Créateur'),
    'Version': ('Versão', 'Versão', 'Versión', 'Version'),
    'License': ('Licença', 'Licença', 'Licencia', 'Licence'),
    'A native Linux version is available': (
        'Existe uma versão nativa para Linux', 'Existe uma versão nativa para Linux',
        'Existe una versión nativa para Linux', 'Une version native pour Linux existe'),
    'A good free Linux alternative is available': (
        'Existe uma boa alternativa gratuita para Linux', 'Existe uma boa alternativa gratuita para Linux',
        'Existe una buena alternativa gratuita para Linux', 'Une bonne alternative gratuite pour Linux existe'),
    '{windows} has a native Linux version: {name}.\nIt is usually faster and more stable than running the Windows version with WINE.': (
        '{windows} tem uma versão nativa para Linux: {name}.\nCostuma ser mais rápida e estável do que executar a versão Windows com o WINE.',
        '{windows} tem uma versão nativa para Linux: {name}.\nCostuma ser mais rápida e estável do que executar a versão Windows com o WINE.',
        '{windows} tiene una versión nativa para Linux: {name}.\nSuele ser más rápida y estable que ejecutar la versión de Windows con WINE.',
        '{windows} a une version native pour Linux : {name}.\nElle est généralement plus rapide et plus stable que la version Windows avec WINE.'),
    '{windows} can be replaced by {name}, a good free app for Linux.\nIt is usually faster and more stable than running the Windows version with WINE.': (
        '{windows} pode ser substituída por {name}, uma boa app gratuita para Linux.\nCostuma ser mais rápida e estável do que executar a versão Windows com o WINE.',
        '{windows} pode ser substituído por {name}, um bom app gratuito para Linux.\nCostuma ser mais rápido e estável do que executar a versão Windows com o WINE.',
        '{windows} se puede sustituir por {name}, una buena app gratuita para Linux.\nSuele ser más rápida y estable que ejecutar la versión de Windows con WINE.',
        '{windows} peut être remplacé par {name}, une bonne application gratuite pour Linux.\nElle est généralement plus rapide et plus stable que la version Windows avec WINE.'),
    'Continue installing the Windows app': (
        'Continuar a instalar a app Windows', 'Continuar instalando o app do Windows',
        'Continuar instalando la app de Windows', "Continuer l'installation de l'app Windows"),
    'Get {name} in the store': (
        'Obter {name} na loja', 'Obter {name} na loja', 'Obtener {name} en la tienda', 'Obtenir {name} dans la boutique'),
    'Could not open the system store.': (
        'Não foi possível abrir a loja do sistema.', 'Não foi possível abrir a loja do sistema.',
        'No se pudo abrir la tienda del sistema.', "Impossible d'ouvrir la boutique du système."),
    # categories
    'Games': ('Jogos', 'Jogos', 'Juegos', 'Jeux'),
    'Internet': ('Internet', 'Internet', 'Internet', 'Internet'),
    'Office': ('Escritório', 'Escritório', 'Oficina', 'Bureautique'),
    'Graphics': ('Gráficos', 'Gráficos', 'Gráficos', 'Graphisme'),
    'Multimedia': ('Multimédia', 'Multimídia', 'Multimedia', 'Multimédia'),
    'Development': ('Programação', 'Desenvolvimento', 'Desarrollo', 'Développement'),
    'Utilities': ('Utilitários', 'Utilitários', 'Utilidades', 'Utilitaires'),
    'System': ('Sistema', 'Sistema', 'Sistema', 'Système'),
    'Education': ('Educação', 'Educação', 'Educación', 'Éducation'),
    'Science': ('Ciência', 'Ciência', 'Ciencia', 'Science'),
    # progress messages
    'Analyzing the installer…': (
        'A analisar o instalador…', 'Analisando o instalador…',
        'Analizando el instalador…', "Analyse de l'installateur…"),
    'Installing system components (WINE)…': (
        'A instalar componentes do sistema (WINE)…', 'Instalando componentes do sistema (WINE)…',
        'Instalando componentes del sistema (WINE)…', 'Installation des composants système (WINE)…'),
    'Creating the WINE environment…': (
        'A criar o ambiente WINE…', 'Criando o ambiente WINE…',
        'Creando el entorno WINE…', "Création de l'environnement WINE…"),
    'Installing dependency: {name}…': (
        'A instalar dependência: {name}…', 'Instalando dependência: {name}…',
        'Instalando dependencia: {name}…', 'Installation de la dépendance : {name}…'),
    'Installing the program…': (
        'A instalar o programa…', 'Instalando o programa…',
        'Instalando el programa…', 'Installation du programme…'),
    'Follow the installer window to finish the installation.': (
        'Siga a janela do instalador para concluir a instalação.',
        'Siga a janela do instalador para concluir a instalação.',
        'Sigue la ventana del instalador para completar la instalación.',
        "Suivez la fenêtre de l'installateur pour terminer l'installation."),
    'Detecting the installed program…': (
        'A detetar o programa instalado…', 'Detectando o programa instalado…',
        'Detectando el programa instalado…', 'Détection du programme installé…'),
    'Checking dependencies…': (
        'A verificar dependências…', 'Verificando dependências…',
        'Comprobando dependencias…', 'Vérification des dépendances…'),
    'Saving to the protected folder…': (
        'A guardar na pasta protegida…', 'Salvando na pasta protegida…',
        'Guardando en la carpeta protegida…', 'Enregistrement dans le dossier protégé…'),
    'Adding to the system menu…': (
        'A adicionar ao menu do sistema…', 'Adicionando ao menu do sistema…',
        'Añadiendo al menú del sistema…', 'Ajout au menu du système…'),
    'Done': ('Concluído', 'Concluído', 'Listo', 'Terminé'),
    'Removing from the system menu…': (
        'A remover do menu do sistema…', 'Removendo do menu do sistema…',
        'Quitando del menú del sistema…', 'Suppression du menu du système…'),
    'Removing files…': (
        'A remover ficheiros…', 'Removendo arquivos…', 'Eliminando archivos…', 'Suppression des fichiers…'),
    # errors
    'Installation cancelled.': (
        'Instalação cancelada.', 'Instalação cancelada.', 'Instalación cancelada.', 'Installation annulée.'),
    'WINE could not be installed. Check your internet connection and try again.': (
        'Não foi possível instalar o WINE. Verifique a ligação à Internet e tente novamente.',
        'Não foi possível instalar o WINE. Verifique a conexão com a Internet e tente novamente.',
        'No se pudo instalar WINE. Comprueba tu conexión a Internet e inténtalo de nuevo.',
        "Impossible d'installer WINE. Vérifiez votre connexion Internet et réessayez."),
    'Could not create the WINE environment.': (
        'Não foi possível criar o ambiente WINE.', 'Não foi possível criar o ambiente WINE.',
        'No se pudo crear el entorno WINE.', "Impossible de créer l'environnement WINE."),
    'The installer finished but nothing was installed.': (
        'O instalador terminou mas nada foi instalado.', 'O instalador terminou, mas nada foi instalado.',
        'El instalador terminó pero no se instaló nada.', "L'installateur s'est terminé mais rien n'a été installé."),
    'Could not save the app in the protected folder.': (
        'Não foi possível guardar a app na pasta protegida.', 'Não foi possível salvar o app na pasta protegida.',
        'No se pudo guardar la app en la carpeta protegida.',
        "Impossible d'enregistrer l'application dans le dossier protégé."),
    'Administrator helper not available (pkexec/polkit).': (
        'Auxiliar de administrador indisponível (pkexec/polkit).',
        'Auxiliar de administrador indisponível (pkexec/polkit).',
        'Asistente de administrador no disponible (pkexec/polkit).',
        "Assistant administrateur indisponible (pkexec/polkit)."),
    'This 32-bit installer needs 32-bit WINE support, which could not be installed.': (
        'Este instalador de 32 bits precisa de suporte WINE de 32 bits, que não foi possível instalar.',
        'Este instalador de 32 bits precisa de suporte WINE de 32 bits, que não foi possível instalar.',
        'Este instalador de 32 bits necesita soporte WINE de 32 bits, que no se pudo instalar.',
        "Cet installateur 32 bits nécessite la prise en charge WINE 32 bits, qui n'a pas pu être installée."),
    'Could not uninstall the app.': (
        'Não foi possível desinstalar a app.', 'Não foi possível desinstalar o app.',
        'No se pudo desinstalar la app.', "Impossible de désinstaller l'application."),
    'Store': (
        'Loja',
        'Loja',
        'Tienda',
        'Boutique'),
    'Windows app store': (
        'Loja de apps Windows',
        'Loja de apps do Windows',
        'Tienda de apps de Windows',
        "Boutique d'applications Windows"),
    'Search apps…': (
        'Pesquisar apps…',
        'Pesquisar apps…',
        'Buscar apps…',
        'Rechercher des applications…'),
    'All categories': (
        'Todas as categorias',
        'Todas as categorias',
        'Todas las categorías',
        'Toutes les catégories'),
    'Install': (
        'Instalar',
        'Instalar',
        'Instalar',
        'Installer'),
    'Installed': (
        'Instalada',
        'Instalado',
        'Instalada',
        'Installée'),
    'Back to my apps': (
        'Voltar às minhas apps',
        'Voltar aos meus apps',
        'Volver a mis apps',
        'Retour à mes applications'),
    'No apps found.': (
        'Nenhuma app encontrada.',
        'Nenhum app encontrado.',
        'No se encontraron apps.',
        'Aucune application trouvée.'),
    '{n} apps': (
        '{n} apps',
        '{n} apps',
        '{n} apps',
        '{n} applications'),
    'Catalog: winget + Bottles': (
        'Catálogo: winget + Bottles',
        'Catálogo: winget + Bottles',
        'Catálogo: winget + Bottles',
        'Catalogue : winget + Bottles'),
    'Install {name}?': (
        'Instalar {name}?',
        'Instalar {name}?',
        '¿Instalar {name}?',
        'Installer {name} ?'),
    'The installer will be downloaded from the publisher, verified and installed in its own WINE environment, with all the libraries it needs.': (
        'O instalador será descarregado do fabricante, verificado e instalado num ambiente WINE próprio, com todas as bibliotecas de que precisa.',
        'O instalador será baixado do fabricante, verificado e instalado em um ambiente WINE próprio, com todas as bibliotecas necessárias.',
        'El instalador se descargará del fabricante, se verificará y se instalará en un entorno WINE propio, con todas las bibliotecas que necesita.',
        "L'installateur sera téléchargé chez l'éditeur, vérifié et installé dans un environnement WINE dédié, avec toutes les bibliothèques nécessaires."),
    'Looking up the installer…': (
        'A procurar o instalador…',
        'Procurando o instalador…',
        'Buscando el instalador…',
        "Recherche de l'installateur…"),
    'Downloading the installer…': (
        'A descarregar o instalador…',
        'Baixando o instalador…',
        'Descargando el instalador…',
        "Téléchargement de l'installateur…"),
    'Downloading the installer… {done} of {total} MB': (
        'A descarregar o instalador… {done} de {total} MB',
        'Baixando o instalador… {done} de {total} MB',
        'Descargando el instalador… {done} de {total} MB',
        "Téléchargement de l'installateur… {done} sur {total} Mo"),
    'Verifying the installer…': (
        'A verificar o instalador…',
        'Verificando o instalador…',
        'Verificando el instalador…',
        "Vérification de l'installateur…"),
    'No installer available for this program.': (
        'Não há instalador disponível para este programa.',
        'Não há instalador disponível para este programa.',
        'No hay instalador disponible para este programa.',
        'Aucun installateur disponible pour ce programme.'),
    'The download address is not secure (HTTPS required).': (
        'O endereço de descarga não é seguro (é necessário HTTPS).',
        'O endereço de download não é seguro (HTTPS necessário).',
        'La dirección de descarga no es segura (se requiere HTTPS).',
        "L'adresse de téléchargement n'est pas sécurisée (HTTPS requis)."),
    'Could not download the installer. Check your internet connection.': (
        'Não foi possível descarregar o instalador. Verifique a ligação à Internet.',
        'Não foi possível baixar o instalador. Verifique sua conexão com a Internet.',
        'No se pudo descargar el instalador. Comprueba tu conexión a Internet.',
        "Impossible de télécharger l'installateur. Vérifiez votre connexion Internet."),
    'The downloaded file does not match its official checksum and was discarded.': (
        'O ficheiro descarregado não corresponde à soma de verificação oficial e foi descartado.',
        'O arquivo baixado não corresponde à soma de verificação oficial e foi descartado.',
        'El archivo descargado no coincide con su suma de verificación oficial y se descartó.',
        'Le fichier téléchargé ne correspond pas à sa somme de contrôle officielle et a été supprimé.'),
    'The downloaded file is not a Windows installer.': (
        'O ficheiro descarregado não é um instalador do Windows.',
        'O arquivo baixado não é um instalador do Windows.',
        'El archivo descargado no es un instalador de Windows.',
        "Le fichier téléchargé n'est pas un installateur Windows."),
    'This installer downloads the program online and WINE could not complete it. Try again and follow the installer window, or use the native Linux version.': (
        'Este instalador descarrega o programa online e o WINE não conseguiu concluí-lo. Tente de novo e siga a janela do instalador, ou use a versão nativa para Linux.',
        'Este instalador baixa o programa online e o WINE não conseguiu concluí-lo. Tente de novo e siga a janela do instalador, ou use a versão nativa para Linux.',
        'Este instalador descarga el programa en línea y WINE no pudo completarlo. Inténtalo de nuevo y sigue la ventana del instalador, o usa la versión nativa para Linux.',
        "Cet installateur télécharge le programme en ligne et WINE n'a pas pu le terminer. Réessayez en suivant la fenêtre de l'installateur, ou utilisez la version native pour Linux."),
    '{n} s': (
        '{n} s',
        '{n} s',
        '{n} s',
        '{n} s'),
    '{n} min': (
        '{n} min',
        '{n} min',
        '{n} min',
        '{n} min'),
    'Waiting for you in the installer window. The time depends on you.': (
        'À espera de si na janela do instalador. O tempo depende de si.',
        'Aguardando você na janela do instalador. O tempo depende de você.',
        'Esperándote en la ventana del instalador. El tiempo depende de ti.',
        "En attente de vous dans la fenêtre de l'installateur. La durée dépend de vous."),
    'Estimated time: {total}  ·  Remaining: ~{left}': (
        'Tempo estimado: {total}  ·  Restante: ~{left}',
        'Tempo estimado: {total}  ·  Restante: ~{left}',
        'Tiempo estimado: {total}  ·  Restante: ~{left}',
        'Durée estimée : {total}  ·  Restant : ~{left}'),
    'Some programs take a few minutes: the installation is running, please wait.': (
        'Alguns programas demoram alguns minutos: a instalação está a decorrer, aguarde.',
        'Alguns programas demoram alguns minutos: a instalação está em andamento, aguarde.',
        'Algunos programas tardan unos minutos: la instalación está en curso, espera.',
        "Certains programmes prennent quelques minutes : l'installation est en cours, patientez."),
    'Open .exe / .msi files with this app (double click)': (
        'Abrir ficheiros .exe / .msi com esta app (duplo clique)',
        'Abrir arquivos .exe / .msi com este app (duplo clique)',
        'Abrir archivos .exe / .msi con esta app (doble clic)',
        'Ouvrir les fichiers .exe / .msi avec cette app (double-clic)'),
    'Experimental: this program may not work under WINE': (
        'Experimental: este programa pode não funcionar no WINE',
        'Experimental: este programa pode não funcionar no WINE',
        'Experimental: este programa puede no funcionar en WINE',
        'Expérimental : ce programme peut ne pas fonctionner sous WINE'),
    'This program is known to work poorly under WINE (its window may stay black or empty). Install anyway?': (
        'Este programa funciona mal no WINE (a janela pode ficar preta ou vazia). Instalar mesmo assim?',
        'Este programa funciona mal no WINE (a janela pode ficar preta ou vazia). Instalar mesmo assim?',
        'Este programa funciona mal en WINE (la ventana puede quedar negra o vacía). ¿Instalar de todos modos?',
        'Ce programme fonctionne mal sous WINE (sa fenêtre peut rester noire ou vide). Installer quand même ?'),
    'Show the FPS counter in games (MangoHud)': (
        'Mostrar contador de FPS nos jogos (MangoHud)',
        'Mostrar contador de FPS nos jogos (MangoHud)',
        'Mostrar el contador de FPS en los juegos (MangoHud)',
        'Afficher le compteur de FPS dans les jeux (MangoHud)'),
    'Catalog updated: {n} programs': (
        'Catálogo atualizado: {n} programas',
        'Catálogo atualizado: {n} programas',
        'Catálogo actualizado: {n} programas',
        'Catalogue mis à jour : {n} programmes'),
}

_LANGS = ('pt-PT', 'pt-BR', 'es', 'fr')


def detect_language():
    """Return one of: en, pt-PT, pt-BR, es, fr — from the system language."""
    names = []
    for raw in GLib.get_language_names():
        n = raw.split('.')[0].split('@')[0].replace('-', '_')
        if n and n not in ('C', 'POSIX') and n not in names:
            names.append(n)
    for n in names:
        low = n.lower()
        if low.startswith('pt'):
            return 'pt-BR' if low == 'pt_br' else 'pt-PT'
        if low.startswith('es'):
            return 'es'
        if low.startswith('fr'):
            return 'fr'
        if low.startswith('en'):
            return 'en'
    return 'en'


LANG = detect_language()


def gettext(msg):
    row = _T.get(msg)
    if row is None or LANG == 'en':
        return msg
    return row[_LANGS.index(LANG)]


_ = gettext
