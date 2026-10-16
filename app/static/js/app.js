document.addEventListener("DOMContentLoaded", function () {
  // 1. Inicialização de TomSelect para dropdowns pesquisáveis
  document.querySelectorAll(".tom-select").forEach(function (el) {
    if (!el.tomselect) {
      new TomSelect(el, {
        create: false,
        sortField: { field: "text", direction: "asc" },
        placeholder: el.getAttribute("placeholder") || "Selecione...",
      });
    }
  });

  // 2. Toggle da Sidebar para telas menores
  const toggleBtn = document.getElementById("sidebar-toggle");
  const sidebar = document.getElementById("sidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("d-none");
    });
  }

  // 3. Máscaras de entrada e padronização de campos
  function initInputMasks() {
    // Documento: CPF (000.000.000-00) ou CNPJ (00.000.000/0000-00)
    document.querySelectorAll(".mask-cnpj, .mask-document").forEach(function (input) {
      input.setAttribute("maxlength", "18");
      input.addEventListener("input", function (e) {
        let v = e.target.value.replace(/\D/g, "").slice(0, 14);
        if (v.length > 12) {
          v = v.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{1,2})$/, "$1.$2.$3/$4-$5");
        } else if (v.length > 11) {
          v = v.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})$/, "$1.$2.$3/$4");
        } else if (v.length > 9) {
          v = v.replace(/^(\d{3})(\d{3})(\d{3})(\d{1,2})$/, "$1.$2.$3-$4");
        } else if (v.length > 6) {
          v = v.replace(/^(\d{3})(\d{3})(\d{1,3})$/, "$1.$2.$3");
        } else if (v.length > 3) {
          v = v.replace(/^(\d{3})(\d{1,3})$/, "$1.$2");
        }
        e.target.value = v;
      });
    });

    // Telefone: (00) 00000-0000 ou (00) 0000-0000
    document.querySelectorAll(".mask-phone").forEach(function (input) {
      input.setAttribute("maxlength", "15");
      input.addEventListener("input", function (e) {
        let v = e.target.value.replace(/\D/g, "").slice(0, 11);
        if (v.length > 10) {
          v = v.replace(/^(\d{2})(\d{5})(\d{4})$/, "($1) $2-$3");
        } else if (v.length > 6) {
          v = v.replace(/^(\d{2})(\d{4})(\d{0,4})$/, "($1) $2-$3");
        } else if (v.length > 2) {
          v = v.replace(/^(\d{2})(\d{0,5})$/, "($1) $2");
        } else if (v.length > 0) {
          v = v.replace(/^(\d{0,2})$/, "($1");
        }
        e.target.value = v;
      });
    });

    // Processo CNJ: 0000000-00.0000.5.00.0000
    document.querySelectorAll(".mask-cnj").forEach(function (input) {
      input.setAttribute("maxlength", "25");
      input.addEventListener("input", function (e) {
        let v = e.target.value.replace(/\D/g, "").slice(0, 20);
        if (v.length > 16) {
          v = v.replace(/^(\d{7})(\d{2})(\d{4})(\d{1})(\d{2})(\d{1,4})$/, "$1-$2.$3.$4.$5.$6");
        } else if (v.length > 14) {
          v = v.replace(/^(\d{7})(\d{2})(\d{4})(\d{1})(\d{1,2})$/, "$1-$2.$3.$4.$5");
        } else if (v.length > 13) {
          v = v.replace(/^(\d{7})(\d{2})(\d{4})(\d{1})$/, "$1-$2.$3.$4");
        } else if (v.length > 9) {
          v = v.replace(/^(\d{7})(\d{2})(\d{1,4})$/, "$1-$2.$3");
        } else if (v.length > 7) {
          v = v.replace(/^(\d{7})(\d{1,2})$/, "$1-$2");
        }
        e.target.value = v;
      });
    });
  }

  initInputMasks();

  // 4. Inicialização do FullCalendar na tela da Agenda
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
      datesSet: function (info) {
        const monthPicker = document.getElementById("calendar-month-picker");
        if (monthPicker) {
          const midDate = new Date((info.start.getTime() + info.end.getTime()) / 2);
          const y = midDate.getFullYear();
          const m = String(midDate.getMonth() + 1).padStart(2, "0");
          monthPicker.value = `${y}-${m}`;
        }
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

    // Conectar seletor de mês ao calendário
    const monthPicker = document.getElementById("calendar-month-picker");
    if (monthPicker) {
      monthPicker.addEventListener("change", function () {
        if (this.value) {
          calendar.gotoDate(this.value + "-01");
        }
      });
    }

    // Recarregar eventos ao alterar filtros
    document.querySelectorAll(".agenda-filter").forEach(function (filterEl) {
      filterEl.addEventListener("change", function () {
        calendar.refetchEvents();
      });
    });
  }
});
