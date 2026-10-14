document.addEventListener("DOMContentLoaded", function () {
  // Inicialização de TomSelect para dropdowns pesquisáveis
  document.querySelectorAll(".tom-select").forEach(function (el) {
    if (!el.tomselect) {
      new TomSelect(el, {
        create: false,
        sortField: { field: "text", direction: "asc" },
        placeholder: el.getAttribute("placeholder") || "Selecione...",
      });
    }
  });

  // Toggle da Sidebar para telas menores
  const toggleBtn = document.getElementById("sidebar-toggle");
  const sidebar = document.getElementById("sidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("d-none");
    });
  }

  // Inicialização do FullCalendar na tela da Agenda
  const calendarEl = document.getElementById("agenda-calendar");
  if (calendarEl) {
    const calendar = new FullCalendar.Calendar(calendarEl, {
      locale: "pt-br",
      initialView: "dayGridMonth",
      headerToolbar: {
        left: "prev,next today",
        center: "title",
        right: "dayGridMonth,timeGridWeek,timeGridDay,listMonth",
      },
      buttonText: {
        today: "Hoje",
        month: "Mês",
        week: "Semana",
        day: "Dia",
        list: "Lista",
      },
      events: function (fetchInfo, successCallback, failureCallback) {
        const params = new URLSearchParams({
          start: fetchInfo.startStr,
          end: fetchInfo.endStr,
        });

        // Adiciona filtros selecionados
        const clientFilter = document.getElementById("filter-client");
        if (clientFilter && clientFilter.value) params.append("client_id", clientFilter.value);

        const calcFilter = document.getElementById("filter-calculator");
        if (calcFilter && calcFilter.value) params.append("calculator_id", calcFilter.value);

        const statusFilter = document.getElementById("filter-status");
        if (statusFilter && statusFilter.value) params.append("status", statusFilter.value);

        const typeFilter = document.getElementById("filter-type");
        if (typeFilter && typeFilter.value) params.append("type_id", typeFilter.value);

        fetch("/api/v1/agenda/events?" + params.toString())
          .then((res) => res.json())
          .then((events) => successCallback(events))
          .catch((err) => failureCallback(err));
      },
      eventClick: function (info) {
        if (info.event.url) {
          window.location.href = info.event.url;
          info.jsEvent.preventDefault();
        }
      },
      height: "auto",
      dayMaxEvents: 3,
    });

    calendar.render();

    // Recarregar eventos ao alterar filtros
    document.querySelectorAll(".agenda-filter").forEach(function (filterEl) {
      filterEl.addEventListener("change", function () {
        calendar.refetchEvents();
      });
    });
  }
});
