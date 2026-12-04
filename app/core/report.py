from fpdf import FPDF, FontFace
import ast
import os
from decimal import Decimal, ROUND_HALF_UP

def round_for_report(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def format_formula(formula):
    """Add layout to logical expressions without changing their syntax tree."""
    operators = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<",
                 ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}

    def render(node, indent=0):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in operators:
            return f"{render(node.left, indent)} {operators[type(node.ops[0])]} {render(node.comparators[0], indent)}"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name in ("And", "If") or (name == "Or" and len(ast.unparse(node)) > 80):
                args = [" " * (indent + 4) + render(arg, indent + 4) for arg in node.args]
                args += [" " * (indent + 4) + f"{kw.arg}={render(kw.value, indent + 4)}" for kw in node.keywords]
                return name + "(\n" + ",\n".join(args) + "\n" + " " * indent + ")"
        return ast.unparse(node)

    return render(ast.parse(formula, mode="eval").body)

def get_rule_presentation(rule):
    presentation = rule.get("presentation")
    if presentation:
        expected = ast.dump(ast.parse(presentation["formula"], mode="eval"))
        actual = ast.dump(ast.parse(rule["formula"], mode="eval"))
        if expected != actual:
            raise ValueError(f"Rule {rule['id']}: financial reading must be reviewed after formula changes")
    return presentation

def write_initial_rule(pdf, rule, title, body, technical=False):
    width = pdf.epw
    family, size, line_height = ("Courier", 9, 4.8) if technical else ("Helvetica", 10.5, 5.8)
    gap = 4 if technical else 7
    evidence = f"PDF p. {rule.get('evidence_page', '-')} | {rule['evidence']}"
    pdf.set_font(family, size=size)
    body_height = pdf.multi_cell(width, line_height, body, dry_run=True, output="HEIGHT")
    pdf.set_font("Helvetica", size=8.5)
    evidence_height = pdf.multi_cell(width, 4.5, evidence, dry_run=True, output="HEIGHT")
    if pdf.will_page_break(10 + body_height + evidence_height + gap):
        pdf.add_page()
    pdf.set_text_color(19, 44, 67)
    pdf.set_font("Helvetica", 'B', 12)
    pdf.multi_cell(width, 8, f"Rule {rule['id']} / {title}", align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font(family, size=size)
    pdf.set_fill_color(242, 246, 249)
    pdf.multi_cell(width, line_height, body, fill=technical, align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_font("Helvetica", size=8.5)
    pdf.set_text_color(67, 98, 121)
    pdf.multi_cell(width, 4.5, evidence, align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(221, 230, 237)
    pdf.line(pdf.l_margin, pdf.get_y() + 2, pdf.w - pdf.r_margin, pdf.get_y() + 2)
    pdf.ln(gap)

class InitialReportPDF(FPDF):
    report_label = "CONTRACT MODEL / REVIEW COPY"
    footer_label = "Contract formalization"

    def header(self):
        self.set_y(9)
        self.set_font("Helvetica", 'B', 8)
        self.set_text_color(40, 94, 133)
        self.cell(0, 5, "COVENANTMAGUS", new_x="LMARGIN", new_y="TOP")
        self.set_font("Helvetica", size=8)
        self.cell(0, 5, self.report_label, align="R")
        self.set_y(self.t_margin)

    def footer(self):
        self.set_draw_color(213, 223, 232)
        self.line(self.l_margin, self.h - 17, self.w - self.r_margin, self.h - 17)
        self.set_y(-13)
        self.set_font("Helvetica", size=7.5)
        self.set_text_color(67, 98, 121)
        self.cell(0, 5, self.footer_label, new_x="LMARGIN", new_y="TOP")
        self.cell(0, 5, f"{self.page_no():02d} / {{nb}}", align="R")

def generate_initial_report(logics, output_path):
    pdf = InitialReportPDF('P', 'mm', 'A4')
    pdf.set_margins(17, 24, 17)
    pdf.set_auto_page_break(auto=True, margin=23)
    pdf.alias_nb_pages()
    pdf.add_page()
    width = pdf.epw
    pdf.set_text_color(19, 44, 67)
    pdf.set_font("Helvetica", 'B', 26)
    pdf.cell(0, 15, "Contract formalization", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 94, 133)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(width, 6, logics.get('contract_name', 'Unnamed'), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", size=9)
    pdf.cell(0, 7, f"Model: {logics.get('audit_id', 'Unnamed')}", new_x="LMARGIN", new_y="NEXT")
    if logics.get("model_status"):
        pdf.set_fill_color(249, 241, 220)
        pdf.set_text_color(112, 85, 33)
        pdf.set_font("Helvetica", 'B', 8)
        pdf.cell(0, 8, "  " + logics["model_status"].replace("_", " "), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(7)
    pdf.set_text_color(19, 44, 67)
    pdf.set_font("Helvetica", 'B', 15)
    pdf.cell(0, 11, "1. Variables", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=9)
    pdf.set_draw_color(218, 226, 233)
    pdf.set_line_width(0.2)
    with pdf.table(col_widths=(77, 87, 14), line_height=4.6, padding=2,
                   text_align=("LEFT", "LEFT", "CENTER"),
                   borders_layout="HORIZONTAL_LINES",
                   headings_style=FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(19, 44, 67))) as inventory:
        row = inventory.row()
        for title in ("Variable", "Definition", "Page"):
            row.cell(title)
        for number, variable in enumerate(logics.get("variables", [])):
            row = inventory.row(style=FontFace(fill_color=(246, 249, 251) if number % 2 == 0 else (255, 255, 255)))
            row.cell(variable.get("label", variable["name"]), style=FontFace(emphasis="BOLD"))
            role = variable.get("role")
            definition = variable.get("definition", "")
            row.cell(f"{role.capitalize()}: {definition}" if role else definition)
            row.cell(str(variable.get("definition_page", "-")))

    pdf.add_page()
    pdf.set_text_color(19, 44, 67)
    pdf.set_font("Helvetica", 'B', 22)
    pdf.cell(0, 14, "2. Financial rules", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(width, 6, "Proposed rules for discussion and approval. No financial inputs or verification results are included. Rule numbers link to the exact expressions in the technical appendix.",
                   align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    for condition in logics.get("logical_conditions", []):
        presentation = get_rule_presentation(condition)
        title = presentation["title"] if presentation else condition.get("kind", "Technical expression").capitalize()
        body = "\n\n".join(presentation["paragraphs"]) if presentation else format_formula(condition["formula"])
        write_initial_rule(pdf, condition, title, body, technical=not bool(presentation))

    if logics.get("assumptions"):
        pdf.add_page()
        pdf.set_text_color(20, 43, 62)
        pdf.set_font("Helvetica", 'B', 20)
        pdf.cell(0, 14, "3. Model assumptions for review", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)
        for number, assumption in enumerate(logics["assumptions"], 1):
            pdf.multi_cell(width, 6, f"{number}. {assumption}", align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(4)

    if any(rule.get("presentation") for rule in logics.get("logical_conditions", [])):
        pdf.add_page()
        pdf.set_text_color(20, 43, 62)
        pdf.set_font("Helvetica", 'B', 20)
        pdf.cell(0, 14, "Appendix A. Technical identifiers", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=9)
        pdf.multi_cell(width, 6, "Names used in the executable model and their corresponding financial labels.",
                       align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        pdf.set_font("Helvetica", size=9)
        for variable in logics.get("variables", []):
            pdf.multi_cell(width, 5, f"{variable['name']}: {variable.get('label', variable['name'])}",
                           align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.add_page()
        pdf.set_text_color(19, 44, 67)
        pdf.set_font("Helvetica", 'B', 20)
        pdf.cell(0, 14, "Appendix B. Executable expressions", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=9)
        pdf.multi_cell(width, 6, "Exact expressions, reformatted only for layout. The financial reading and these expressions form one draft specification for review.",
                       align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        for condition in logics.get("logical_conditions", []):
            write_initial_rule(pdf, condition, "Exact expression", format_formula(condition["formula"]), technical=True)

    dir_name = os.path.dirname(output_path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    pdf.output(output_path)

def generate_final_report(z3_result, logics, cfo_data, output_path):
    pdf = result_report("Formal verification", "PERIOD / FORMAL VERIFICATION")
    pdf.add_page()
    report_title(pdf, "Formal verification", logics.get('contract_name', 'Unnamed'))
    pdf.set_font("Helvetica", size=9)
    pdf.cell(0, 6, f"Audit ID / {logics.get('audit_id', 'Unnamed')}", new_x="LMARGIN", new_y="NEXT")
    if logics.get("model_status"):
        pdf.set_text_color(112, 85, 33)
        pdf.set_fill_color(249, 241, 220)
        pdf.set_font("Helvetica", 'B', 8)
        pdf.cell(0, 8, "  " + logics["model_status"].replace("_", " "), fill=True,
                 new_x="LMARGIN", new_y="NEXT")
    compliant = z3_result.get('is_compliant', False)
    pdf.ln(4)
    pdf.set_fill_color(*(233, 243, 237) if compliant else (250, 235, 233))
    pdf.set_text_color(*(38, 100, 76) if compliant else (151, 58, 58))
    pdf.set_font("Helvetica", 'B', 10)
    status = "PASSED / All modeled constraints satisfied" if compliant else "FAILED / Modeled constraints not satisfied"
    pdf.cell(0, 10, "  " + status, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    calculated = z3_result.get("calculated_values", {})
    for title, values in (("1. Supplied inputs", cfo_data),
                          ("2. Derived model values", {name: value for name, value in calculated.items() if name not in cfo_data})):
        if title.startswith("2."):
            pdf.add_page()
        pdf.set_text_color(19, 44, 67)
        pdf.set_font("Helvetica", 'B', 15)
        pdf.cell(0, 11, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=9)
        pdf.set_draw_color(218, 226, 233)
        if values:
            with pdf.table(col_widths=(105, 45, 26), line_height=4.6, padding=1,
                           text_align=("LEFT", "RIGHT", "CENTER"), borders_layout="HORIZONTAL_LINES",
                           headings_style=FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(19, 44, 67))) as table:
                row = table.row()
                for heading in ("Variable", "Value", "Origin"):
                    row.cell(heading)
                for number, (name, value) in enumerate(values.items()):
                    row = table.row(style=FontFace(fill_color=(246, 249, 251) if number % 2 == 0 else (255, 255, 255)))
                    row.cell(name)
                    row.cell(f"{round_for_report(value):,.2f}" if isinstance(value, (int, float)) else str(value),
                             style=FontFace(emphasis="BOLD"))
                    row.cell("CFO input" if name in cfo_data else "Z3 derived")
        else:
            pdf.multi_cell(0, 6, "No satisfying model is available; derived values are not reported.",
                           new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
    pdf.set_font("Helvetica", size=8.5)
    pdf.set_text_color(67, 98, 121)
    pdf.multi_cell(0, 5, "Values are displayed to two decimals; verification uses the model's exact expressions. Units and definitions follow the contract formalization.\nThe result applies to the supplied inputs and modeled constraints. A draft demo result does not represent a signed client verification.",
                   new_x="LMARGIN", new_y="NEXT")
    if not compliant:
        pdf.multi_cell(0, 5, "Conflicting rule IDs: " + ", ".join(z3_result.get("conflict_rules", [])),
                       new_x="LMARGIN", new_y="NEXT")
    pdf.output(output_path)

def result_report(title, label):
    """Use the contract model's page style for portfolio reports."""
    pdf = InitialReportPDF('P', 'mm', 'A4')
    pdf.report_label = label
    pdf.footer_label = title
    pdf.set_margins(17, 24, 17)
    pdf.set_auto_page_break(auto=True, margin=23)
    pdf.alias_nb_pages()
    return pdf

def report_title(pdf, title, subtitle):
    pdf.set_text_color(19, 44, 67)
    pdf.set_font("Helvetica", 'B', 26)
    pdf.multi_cell(0, 12, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 94, 133)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, subtitle, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(9)

def report_variable_label(name):
    return {
        "debt": "Consolidated Indebtedness",
        "ebitda": "Covenant-Defined EBITDA",
        "debt_ratio_after": "Debt-to-Capitalization Ratio",
        "coverage_after": "Interest Coverage Ratio",
    }.get(name, name.replace("_", " ").title())

def generate_portfolio_report(portfolio, analysis_config, output_path):
    pdf = result_report("Portfolio dashboard", "PORTFOLIO / COMPLIANCE DASHBOARD")
    pdf.add_page()
    report_title(pdf, "Portfolio dashboard", "Financial covenant verification / Quarterly overview")

    for client_id, deal in portfolio.items():
        if pdf.will_page_break(65):
            pdf.add_page()
        pdf.set_text_color(19, 44, 67)
        pdf.set_font("Helvetica", 'B', 15)
        pdf.cell(0, 11, client_id, new_x="LMARGIN", new_y="NEXT")
        config = analysis_config.get(client_id, [])[:2]
        pdf.set_font("Helvetica", size=9)
        pdf.set_draw_color(218, 226, 233)
        with pdf.table(col_widths=(22, 39, 39, 39, 39), line_height=5,
                       padding=3, text_align="CENTER", borders_layout="HORIZONTAL_LINES",
                       headings_style=FontFace(emphasis="BOLD", color=(255, 255, 255),
                                               fill_color=(19, 44, 67))) as table:
            header = table.row()
            for text in ("Year", "Q1", "Q2", "Q3", "Q4"):
                header.cell(text)
            for number, year in enumerate(sorted(deal.history.keys())):
                row = table.row(style=FontFace(fill_color=(246, 249, 251) if number % 2 == 0 else (255, 255, 255)))
                row.cell(str(year), style=FontFace(emphasis="BOLD", color=(19, 44, 67)))
                for quarter in ("Q1", "Q2", "Q3", "Q4"):
                    entry = deal.history[year].get(quarter)
                    if not entry:
                        row.cell("-", style=FontFace(color=(101, 115, 125)))
                        continue
                    result = entry.get("z3_result", {})
                    if result.get("is_compliant"):
                        metrics = []
                        for name in config:
                            value = result.get("calculated_values", {}).get(name)
                            if value is None:
                                value = entry.get("cfo_data", {}).get(name)
                            metrics.append(f"{round_for_report(value):.2f}" if isinstance(value, (int, float)) else str(value))
                        text = "OK" + ("\n" + " / ".join(metrics) if metrics else "")
                        style = FontFace(emphasis="BOLD", color=(38, 100, 76), fill_color=(233, 243, 237))
                    else:
                        text = "BREACH"
                        style = FontFace(emphasis="BOLD", color=(151, 58, 58), fill_color=(250, 235, 233))
                    row.cell(text, style=style)
        pdf.ln(5)
        pdf.set_font("Helvetica", size=8.5)
        pdf.set_text_color(67, 98, 121)
        if config:
            pdf.multi_cell(0, 5, "Ratios on OK cells, in order: " + " / ".join(report_variable_label(name) for name in config),
                           new_x="LMARGIN", new_y="NEXT")
        pdf.multi_cell(0, 5, "OK: all modeled covenants satisfied. BREACH: at least one modeled covenant failed.\n-: no period data supplied.",
                       new_x="LMARGIN", new_y="NEXT")
        pdf.ln(9)
    pdf.output(output_path)

def generate_matrix_report(matrix_results, year, quarter, output_path):
    pdf = result_report("Sensitivity matrix", "PORTFOLIO / SENSITIVITY ANALYSIS")
    for client_id, data in matrix_results.items():
        pdf.add_page()
        report_title(pdf, "Sensitivity matrix", f"Reporting period / {year} {quarter}")
        meta = data["metadata"]
        pdf.set_text_color(19, 44, 67)
        pdf.set_font("Helvetica", 'B', 15)
        pdf.cell(0, 11, client_id, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)
        pdf.set_text_color(40, 94, 133)
        pdf.multi_cell(0, 6, f"Columns / Change in {report_variable_label(meta['var_x'])}\nRows / Change in {report_variable_label(meta['var_y'])}",
                       new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
        pdf.set_font("Helvetica", size=8)
        pdf.set_draw_color(218, 226, 233)
        columns = len(meta["labels_x"])
        with pdf.table(col_widths=(24,) + ((pdf.epw - 24) / columns,) * columns,
                       line_height=5, padding=2, text_align="CENTER",
                       borders_layout="ALL",
                       headings_style=FontFace(emphasis="BOLD", color=(255, 255, 255),
                                               fill_color=(19, 44, 67))) as table:
            header = table.row()
            header.cell("Y / X")
            for label in meta["labels_x"]:
                header.cell(label)
            for label, cells in zip(meta["labels_y"], data["grid"]):
                row = table.row()
                row.cell(label, style=FontFace(emphasis="BOLD", color=(19, 44, 67), fill_color=(242, 246, 249)))
                for cell in cells:
                    compliant = cell["is_compliant"]
                    row.cell("OK" if compliant else "BREACH", style=FontFace(
                        emphasis="BOLD", color=(38, 100, 76) if compliant else (151, 58, 58),
                        fill_color=(233, 243, 237) if compliant else (250, 235, 233)))
        pdf.ln(9)
        pdf.set_text_color(19, 44, 67)
        pdf.set_font("Helvetica", 'B', 12)
        pdf.cell(0, 9, "Individual headroom", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)
        for axis in ("x", "y"):
            name = report_variable_label(meta[f"var_{axis}"])
            pdf.cell(0, 7, f"{name} / {data[f'headroom_{axis}']}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(6)
        pdf.set_text_color(67, 98, 121)
        pdf.set_font("Helvetica", size=8.5)
        pdf.multi_cell(0, 5, "Each cell tests the combined changes shown on the axes. All other supplied inputs remain fixed.\nOK: all modeled covenants satisfied. BREACH: at least one modeled covenant failed.\nIndividual headroom varies one axis at a time, with the other at its baseline; it is estimated on the refined stress grid.",
                       new_x="LMARGIN", new_y="NEXT")
    if not matrix_results:
        pdf.add_page()
        report_title(pdf, "Sensitivity matrix", f"Reporting period / {year} {quarter}")
    pdf.output(output_path)
