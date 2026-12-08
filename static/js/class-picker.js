/* Keeps the stream and subject lists in step with the chosen grade or class.
   Everything still works without this script: the server fixes any mismatch. */
(function () {
  var holder = document.getElementById("curriculum");
  if (!holder) { return; }

  var data;
  try {
    data = JSON.parse(holder.textContent);
  } catch (error) {
    return;
  }

  function fill(select, values, keep) {
    var wanted = values.indexOf(keep) >= 0 ? keep : values[0];
    select.innerHTML = "";
    values.forEach(function (value) {
      var option = document.createElement("option");
      option.value = value;
      option.textContent = value;
      if (value === wanted) { option.selected = true; }
      select.appendChild(option);
    });
  }

  document.querySelectorAll("form").forEach(function (form) {
    var grade = form.querySelector("[data-grade]");
    var stream = form.querySelector("[data-stream]");
    var classSelect = form.querySelector("[data-class-select]");
    var subject = form.querySelector("[data-subject]");

    function currentKey() {
      if (classSelect && classSelect.value) {
        var parts = classSelect.value.split("|");
        return parts[0] + "|" + parts[1];
      }
      if (grade && stream) { return grade.value + "|" + stream.value; }
      return null;
    }

    function updateSubjects() {
      if (!subject) { return; }
      var list = data.subjects[currentKey()];
      if (list) { fill(subject, list, subject.value); }
    }

    function updateStreams() {
      var list = data.streams[grade.value];
      if (list) { fill(stream, list, stream.value); }
    }

    if (grade && stream) {
      updateStreams();
      grade.addEventListener("change", function () {
        updateStreams();
        updateSubjects();
      });
      stream.addEventListener("change", updateSubjects);
    }
    if (classSelect) { classSelect.addEventListener("change", updateSubjects); }
  });
})();
