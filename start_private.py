"""Open a private local register without putting its teacher code in shell history."""

import os
from getpass import getpass

import studio


def main():
    if not os.environ.get("HALIM_TEACHER_CODE"):
        print(
            "The operator sets the teacher code at each launch. It is never written to the database."
        )
        code = getpass(
            "Teacher code for this session (16–512 characters, hidden): "
        ).strip()
        if not 16 <= len(code) <= 512:
            raise SystemExit("Use a code with 16–512 characters.")
        os.environ["HALIM_TEACHER_CODE"] = code
    studio.run()


if __name__ == "__main__":
    main()
