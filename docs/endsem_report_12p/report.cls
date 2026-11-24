\LoadClass[a4paper,12pt]{article}

%--------------------- Packages ------------------------

\RequirePackage[english]{babel} % Language of the document
\RequirePackage[utf8]{inputenc}
\RequirePackage[section]{placeins}
\RequirePackage[T1]{fontenc}
\RequirePackage{mathtools}
\RequirePackage{siunitx}
\RequirePackage{float}
\RequirePackage{graphicx}
\RequirePackage[justification=centering]{caption}
\RequirePackage{subcaption}
\RequirePackage{wallpaper}
\RequirePackage{nomencl}
\RequirePackage{fancyhdr}
\RequirePackage{url}
\RequirePackage[hidelinks]{hyperref}
\RequirePackage{keyval}
\RequirePackage{pdfpages}
\RequirePackage{diagbox}
\usepackage{booktabs}
\usepackage{longtable}
\RequirePackage[left=2.5cm,right=2.5cm,top=2cm,bottom=3.5cm]{geometry}

%-------------------- Report information ----------------------

\newcommand{\subject}[1]{\renewcommand{\subject}{#1}}
\newcommand{\topic}[1]{\renewcommand{\topic}{#1}}
\newcommand{\ttitle}[1]{\renewcommand{\ttitle}{#1}}
\newcommand{\participants}[1]{\renewcommand{\participants}{#1}}
\newcommand{\logo}[1]{\renewcommand{\logo}{#1}}


\newcommand{\buildmargins}{
\makenomenclature
\pagestyle{fancy}
\fancyheadoffset{1cm}
\setlength{\headheight}{2.2cm}
\lhead{\includegraphics[scale=0.4]{logos/IITD_Logo_Small.png}}
\rhead{\nouppercase{\leftmark}}
\rfoot{\thepage}
\cfoot{\textbf{\topic}}
%\lfoot{\subject}
}

\newcommand{\studentinfo}[4]{
\begin{minipage}{5cm}
\centering
\fontsize{9pt}{10pt}\selectfont
Author: \textbf{#1} \par % Student name
Entry No.: #2 \par % ID
Department: #3 \par % Dept.
E-mail: \textit{#4} % Mail
\end{minipage}
}

\newcommand{\collaboratorinfo}[4]{
\begin{minipage}{5cm}
\centering
\fontsize{9pt}{10pt}\selectfont
Author: \textbf{#1} \par % Student name
Entry No.: #2 \par % ID
Department: #3 \par % Dept.
E-mail: \textit{#4} % Mail
\end{minipage}
}

\newcommand{\tutorinfo}[4]{
\begin{minipage}{5cm}
\centering
\fontsize{9pt}{10pt}\selectfont
Author: \textbf{#1} \par% Student name
Entry No.: #2 \par % ID
Department: #3 \par %
E-mail: \textit{#4} % Mail
\end{minipage}
}

\newcommand{\buildcover}{
\begin{titlepage}

    \includegraphics[width=0.45\textwidth]{\logo} % Logo insertion on the front cover
    \hfill
    {\large \subject \par}
    \centering
    \vspace{4cm}
    \rule{\linewidth}{0.2 mm} \\[0.4 cm]
    {\huge \bfseries \topic \par} 
    \vspace{0.25cm} 
    {\ttitle \par} \
    \rule{\linewidth}{0.2 mm} \\[0.4 cm]
    \vspace{2cm}
    
	\begin{minipage}{1\textwidth}
		\centering
        \participants
	\end{minipage}
    
	\vfill
	{\large \today\par} % Date
    \vspace{3cm}
\end{titlepage}
}

\newcommand{\toc}{
\tableofcontents
\newpage
}

