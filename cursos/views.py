from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .models import Curso, Profesor, Estudiante
from .forms import CursoForm, EstudianteForm


# ---------- CURSOS: VISTAS PÚBLICAS ----------
class CursoListView(ListView):
    model = Curso
    template_name = 'cursos/lista.html'
    context_object_name = 'cursos'
    paginate_by = 6  # máximo 6 cursos por página

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q')  # Captura el parámetro ?q= de la URL

        if query:
            # Filtra en el nombre del curso OR en el código OR en el nombre del profesor
            queryset = queryset.filter(
                Q(nombre__icontains=query) |
                Q(codigo__icontains=query) |
                Q(profesor__nombre__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_cursos'] = Curso.objects.count()
        # Envía el término buscado a la plantilla para conservar el texto en el input
        context['query'] = self.request.GET.get('q', '')
        return context


class CursoDetailView(DetailView):
    model = Curso
    template_name = 'cursos/detalle.html'
    context_object_name = 'curso'


# ---------- CURSOS: VISTAS PROTEGIDAS ----------
class CursoCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Curso
    form_class = CursoForm
    template_name = 'cursos/formulario.html'
    success_url = reverse_lazy('web_lista_cursos')
    success_message = "¡El curso '%(nombre)s' fue creado exitosamente!"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Nuevo Curso (Protegido)'
        return context


class CursoUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Curso
    form_class = CursoForm
    template_name = 'cursos/formulario.html'
    success_url = reverse_lazy('web_lista_cursos')
    success_message = "¡El curso '%(nombre)s' fue actualizado correctamente!"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Curso: {self.object.nombre}'
        return context


class CursoDeleteView(LoginRequiredMixin, DeleteView):
    model = Curso
    template_name = 'cursos/curso_confirm_delete.html'
    success_url = reverse_lazy('web_lista_cursos')
    context_object_name = 'curso'

    def form_valid(self, form):
        messages.warning(
            self.request,
            f"El curso '{self.object.nombre}' fue eliminado del sistema."
        )
        return super().form_valid(form)


# ---------- PROFESORES ----------
class ProfesorListView(ListView):
    model = Profesor
    template_name = 'cursos/profesores_lista.html'
    context_object_name = 'profesores'
    paginate_by = 3


class ProfesorDetailView(DetailView):
    model = Profesor
    template_name = 'cursos/profesor_detalle.html'
    context_object_name = 'profesor'


# ---------- LOGIN CON MENSAJE DE BIENVENIDA ----------
class CustomLoginView(LoginView):
    template_name = 'registration/login.html'

    def form_valid(self, form):
        # RETO 2: mensaje de bienvenida
        messages.info(self.request, f"¡Bienvenido de nuevo, {form.get_user().username}!")
        return super().form_valid(form)


# ---------- ESTUDIANTES ----------
# 1. LISTA DE ESTUDIANTES (Paginada + Buscador con Q)
class EstudianteListView(ListView):
    model = Estudiante
    template_name = 'cursos/estudiantes_lista.html'
    context_object_name = 'estudiantes'
    paginate_by = 5

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(
                Q(nombre__icontains=query) |
                Q(apellido__icontains=query) |
                Q(matricula__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '')
        return context


# 2. DETALLE DE ESTUDIANTE
class EstudianteDetailView(DetailView):
    model = Estudiante
    template_name = 'cursos/estudiante_detalle.html'
    context_object_name = 'estudiante'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        estudiante = self.object
        context['cursos_inscritos'] = estudiante.cursos.all()
        context['cursos_disponibles'] = Curso.objects.exclude(estudiantes=estudiante)
        return context


# 3. CREAR ESTUDIANTE (Protegido + Mensaje Flash)
class EstudianteCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Estudiante
    form_class = EstudianteForm
    template_name = 'cursos/estudiante_formulario.html'
    success_url = reverse_lazy('web_lista_estudiantes')
    success_message = "¡El estudiante '%(nombre)s %(apellido)s' fue registrado con éxito!"


# 4. EDITAR ESTUDIANTE
class EstudianteUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Estudiante
    form_class = EstudianteForm
    template_name = 'cursos/estudiante_formulario.html'
    success_url = reverse_lazy('web_lista_estudiantes')
    success_message = "¡Los datos del estudiante '%(nombre)s' fueron actualizados correctamente!"


# 5. ELIMINAR ESTUDIANTE
class EstudianteDeleteView(LoginRequiredMixin, DeleteView):
    model = Estudiante
    template_name = 'cursos/estudiante_confirm_delete.html'
    success_url = reverse_lazy('web_lista_estudiantes')
    context_object_name = 'estudiante'

    def form_valid(self, form):
        estudiante = self.object
        messages.warning(
            self.request,
            f"El estudiante '{estudiante.nombre} {estudiante.apellido}' fue eliminado."
        )
        return super().form_valid(form)


# 6. INSCRIBIR / DESINSCRIBIR
class InscribirEstudianteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        estudiante = get_object_or_404(Estudiante, pk=pk)
        curso_id = request.POST.get('curso')
        if not curso_id:
            messages.error(request, "Selecciona un curso.")
            return redirect('web_detalle_estudiante', pk=pk)

        curso = get_object_or_404(Curso, pk=curso_id)
        if curso.estudiantes.filter(pk=estudiante.pk).exists():
            messages.info(request, f"{estudiante.nombre} ya estaba inscrito en '{curso}'.")
        else:
            curso.estudiantes.add(estudiante)
            messages.success(request, f"{estudiante.nombre} fue inscrito en '{curso}'.")
        return redirect('web_detalle_estudiante', pk=pk)


class DesinscribirEstudianteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        estudiante = get_object_or_404(Estudiante, pk=pk)
        curso = get_object_or_404(Curso, pk=request.POST.get('curso'))
        curso.estudiantes.remove(estudiante)
        messages.warning(request, f"{estudiante.nombre} fue removido de '{curso}'.")
        return redirect('web_detalle_estudiante', pk=pk)