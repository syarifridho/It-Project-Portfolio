def fuzzy_logic(
        amplitude,
        motion
):

    # Kondisi tenang
    if amplitude < 2000:

        if motion == 0:

            return (
                "TENANG",
                20
            )

        else:

            return (
                "BAYI GELISAH",
                40
            )

    # Suara sedang (orang berbicara)
    elif amplitude < 7000:

        if motion == 0:

            return (
                "PERLU PERHATIAN",
                50
            )

        else:

            return (
                "BAYI GELISAH",
                60
            )

    # Tangis bayi jarak dekat
    elif amplitude < 20000:

        return (
            "TANGIS TERDETEKSI",
            80
        )

    # Tangis kuat
    else:

        return (
            "SANGAT PERLU PERHATIAN",
            100
        )