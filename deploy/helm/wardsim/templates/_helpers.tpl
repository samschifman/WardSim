{{/*
SPDX-License-Identifier: Apache-2.0
Helm template helpers for WardSim.
*/}}

{{- define "wardsim.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "wardsim.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{- define "wardsim.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{ include "wardsim.selectorLabels" . }}
{{- end }}

{{- define "wardsim.selectorLabels" -}}
app.kubernetes.io/name: {{ include "wardsim.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "wardsim.componentLabels" -}}
{{ include "wardsim.labels" . }}
app.kubernetes.io/component: {{ .component }}
{{- end }}

{{- define "wardsim.componentSelectorLabels" -}}
{{ include "wardsim.selectorLabels" . }}
app.kubernetes.io/component: {{ .component }}
{{- end }}
