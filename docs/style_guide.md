# FORENSIC X Style Guide

Adhering to a consistent style guide ensures readability, maintainability, and collaboration across the FORENSIC X project.

## Python Code Style (PEP 8)

All Python code should generally follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) guidelines.

### Key Highlights:

-   **Indentation**: 4 spaces.
-   **Line Length**: Max 79 characters.
-   **Naming Conventions**:
    -   `lowercase_with_underscores` for functions, methods, variables, and modules.
    -   `CapitalizedWords` for classes.
    -   `UPPERCASE_WITH_UNDERSCORES` for constants.
-   **Imports**: Group imports at the top of the file in the following order:
    1.  Standard library imports.
    2.  Third-party imports.
    3.  Local application/library specific imports.
    Separate each group with a blank line.

## PyQt6 UI Style

-   **Object Naming**: Use descriptive `objectName` for widgets that need to be styled via QSS or accessed programmatically. (e.g., `#MyCustomButton`, `#OutputTextEdit`).
-   **QSS (Qt Style Sheets)**:
    -   Prefer external `.qss` files (e.g., `theme.qss`) for global styling.
    -   Use `setObjectName` and `#` selector for specific widgets.
    -   Use `setStyleSheet` sparingly for local, widget-specific adjustments.
-   **Layouts**: Always use layouts (e.g., `QVBoxLayout`, `QHBoxLayout`, `QGridLayout`) for widget placement, not fixed coordinates.

## Documentation

-   **Docstrings**: Use [PEP 257](https://www.python.org/dev/peps/pep-0257/) for docstrings on all modules, classes, and public functions/methods.
-   **Inline Comments**: Use sparingly, primarily to explain *why* something is done, not *what*.

## Error Handling

-   Tools should return error messages as strings, preferably prefixed with `[TOOL ERROR]`, for consistent handling by `MainWindow`.

## Version Control (Git)

-   **Commit Messages**: Write clear, concise commit messages.
    -   Start with a brief summary (under 50 characters).
    -   Leave a blank line, then provide a more detailed explanation if necessary.
-   **Branching**: Use feature branches for new development. Merge into `main` (or equivalent) via pull requests.
