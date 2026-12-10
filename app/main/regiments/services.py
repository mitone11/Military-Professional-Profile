from app.models.models import Regiment


def ottieni_reggimenti_mappa():
    """Recupera i reggimenti con coordinate valide ordinati per nome."""

    reggimenti = (
        Regiment.query
        .filter(
            Regiment.latitudine.isnot(None),
            Regiment.longitudine.isnot(None)
        )
        .order_by(Regiment.nome.asc())
        .all()
    )

    return [
        {
            "id": r.id,
            "nome": r.nome,
            "sede": r.sede,
            "latitudine": r.latitudine,
            "longitudine": r.longitudine,
            "simbolo": r.simbolo,
        }
        for r in reggimenti
    ]